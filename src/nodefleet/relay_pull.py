"""Resilient relay pull client for chunked, verified transfers.

Design notes distilled from operating a personal device bridge:

* A relay may be reachable through several ingress URLs (for example a
  fixed subdomain plus rotating tunnel hostnames).  Rotating names expire,
  so the client refreshes the server-verified ingress list each round and
  *drops* stale entries instead of only appending new ones.
* Ingress health is scored: the last working relay sticks to the front,
  failures cool down instead of being retried first on every request.
* Downloads resume with HTTP Range, verify size + SHA-256, and only then
  acknowledge.  A corrupt or truncated chunk is never acked.
* Several chunks download in parallel under one shared rate limit, so a
  single slow chunk no longer blocks the whole queue.
* Requests are HMAC-signed; the shared secret itself never travels.

Configuration lives in a local JSON file (see ``examples/relay-pull.json``)
or environment variables.  Keep that file out of version control: it holds
the signing secret.  This module is an optional execution adapter; the
NodeFleet planner core remains dependency-free and never logs into machines
on its own.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field


def merge_entries(current: list[str], refreshed: list[str],
                  keep_suffixes: tuple[str, ...] = ()) -> list[str]:
    """Merge a server-verified ingress list, dropping rotated stale names.

    Refreshed entries come first.  Entries from ``current`` survive only if
    their host ends with one of ``keep_suffixes`` (fixed subdomains that do
    not rotate).  Order is preserved and duplicates removed.
    """
    merged: list[str] = []
    fixed = [r for r in current
             if any(suffix in r for suffix in keep_suffixes)]
    for relay in list(refreshed) + fixed:
        relay = relay.rstrip("/")
        if relay.startswith("https://") and relay not in merged:
            merged.append(relay)
    return merged


@dataclass
class RelayPool:
    """Ingress URLs ordered by health: sticky last-good, failure cooldown."""

    relays: list[str]
    cooldown_cap_s: float = 60.0
    _health: dict[str, list[float]] = field(default_factory=dict)

    def ordered(self, now: float | None = None) -> list[str]:
        now = time.time() if now is None else now
        return sorted(
            self.relays,
            key=lambda r: (1 if self._health.get(r, [0, 0])[1] > now else 0,
                           self._health.get(r, [0, 0])[0]))

    def mark_success(self, relay: str) -> None:
        self._health[relay] = [0, 0]
        if self.relays and self.relays[0] != relay:
            self.relays.remove(relay)
            self.relays.insert(0, relay)

    def mark_failure(self, relay: str, now: float | None = None) -> None:
        now = time.time() if now is None else now
        health = self._health.setdefault(relay, [0, 0])
        health[0] += 1
        health[1] = now + min(self.cooldown_cap_s, 10 * health[0])


class Throttle:
    """Thread-safe shared rate limiter (bytes/second; <=0 means unlimited)."""

    def __init__(self, rate_bps: float):
        self.rate_bps = rate_bps
        self._next = 0.0
        self._lock = threading.Lock()

    def wait(self, nbytes: int) -> None:
        if self.rate_bps <= 0:
            return
        with self._lock:
            now = time.time()
            start = max(now, self._next)
            self._next = start + nbytes / self.rate_bps
        if start > now:
            time.sleep(min(start - now, 5))


def sign_headers(secret: str, who: str, method: str, path: str,
                 ts: int | None = None) -> dict[str, str]:
    """HMAC-SHA256 request signature; the secret itself is never sent."""
    stamp = str(int(time.time()) if ts is None else ts)
    sign = hmac.new(secret.encode(), f"{stamp}\n{method}\n{path}".encode(),
                    hashlib.sha256).hexdigest()
    return {"X-Who": who, "X-Ts": stamp, "X-Sign": sign,
            "User-Agent": "NodeFleetRelayPull/1.0", "Connection": "close"}


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class RelayPullClient:
    """Pull queued files from a relay, verify them, then acknowledge."""

    pool: RelayPool
    recipient: str
    secret: str
    dest: str
    rate_kbps: float = 16384          # 16 MiB/s default
    parallel: int = 4
    keep_suffixes: tuple[str, ...] = ()
    opener: object = field(default_factory=urllib.request.build_opener)

    def __post_init__(self) -> None:
        self.parallel = max(1, min(8, int(self.parallel)))
        self._throttle = Throttle(float(self.rate_kbps) * 1024)
        os.makedirs(self.dest, exist_ok=True)

    @classmethod
    def from_config(cls, config: dict) -> "RelayPullClient":
        relays = [r.rstrip("/") for r in
                  (config.get("relays") or [config["relay"]])]
        secret = config.get("secret") or os.environ["NODEFLEET_RELAY_SECRET"]
        return cls(
            pool=RelayPool(relays),
            recipient=config["recipient"],
            secret=secret,
            dest=os.path.expanduser(config.get("dest") or "inbox"),
            rate_kbps=config.get("rate_kbps") or 16384,
            parallel=config.get("parallel") or 4,
            keep_suffixes=tuple(config.get("keep_suffixes") or ()),
        )

    def _open(self, relay: str, method: str, path: str, data, timeout,
              headers=None):
        merged = sign_headers(self.secret, self.recipient, method, path)
        merged.update(headers or {})
        request = urllib.request.Request(relay + path, data=data,
                                         headers=merged, method=method)
        return self.opener.open(request, timeout=timeout)

    def request(self, method: str, path: str, data=None, timeout: float = 30,
                headers=None, retries: int = 4):
        last: Exception | None = None
        for attempt in range(retries):
            for relay in self.pool.ordered():
                try:
                    response = self._open(relay, method, path, data,
                                          timeout, headers)
                    self.pool.mark_success(relay)
                    return response
                except Exception as exc:  # dead ingress -> next relay
                    last = exc
                    self.pool.mark_failure(relay)
            if attempt < retries - 1:
                time.sleep(min(3 * (2 ** attempt), 30))
        raise last  # type: ignore[misc]

    def request_bytes(self, method: str, path: str, data=None,
                      timeout: float = 30) -> bytes:
        with self.request(method, path, data=data, timeout=timeout) as resp:
            return resp.read()

    def refresh_entries(self) -> None:
        try:
            data = json.loads(
                self.request("GET", "/entries", timeout=15, retries=2).read())
            refreshed = [r for r in data.get("relays", [])
                         if r.startswith("https://")]
            if refreshed:
                self.pool.relays = merge_entries(
                    self.pool.relays, refreshed, self.keep_suffixes)
        except Exception:
            pass  # keep the configured list

    def _download(self, item: dict, tmp: str) -> int:
        have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        if item.get("size") and have >= item["size"]:
            have = 0
        for attempt in range(5):
            try:
                headers = {"Range": f"bytes={have}-"} if have else {}
                with self.request("GET", "/get?id=" + item["id"], timeout=60,
                                  headers=headers) as resp, \
                        open(tmp, "ab" if have and resp.status == 206
                             else "wb") as handle:
                    if resp.status != 206:
                        have = 0
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        self._throttle.wait(len(chunk))
                        handle.write(chunk)
                        have += len(chunk)
                return have
            except Exception:
                have = os.path.getsize(tmp) if os.path.exists(tmp) else 0
                if attempt == 4:
                    raise
                time.sleep(min(3 * (2 ** attempt), 30))
        return have

    def pull_once(self) -> list[str]:
        """One round: refresh ingress, pull queue in parallel, verify, ack."""
        self.refresh_entries()
        files = json.loads(
            self.request_bytes("GET", "/list?for=" + self.recipient,
                               timeout=20))

        def one(item: dict) -> str | None:
            name = os.path.basename(item["name"])
            dest = os.path.join(self.dest, name)
            tmp = dest + ".part"
            have = self._download(item, tmp)
            if item.get("size") and have != item["size"]:
                return None                      # keep .part, never ack
            if item.get("sha256") and sha256_file(tmp) != item["sha256"]:
                return None
            os.replace(tmp, dest)
            self.request_bytes("POST", "/ack?id=" + item["id"], data=b"",
                               timeout=20)
            return name

        with ThreadPoolExecutor(max_workers=self.parallel) as pool:
            return [name for name in pool.map(one, files) if name]

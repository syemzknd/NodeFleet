import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from nodefleet.relay_pull import RelayPool, Throttle, merge_entries, sign_headers


def test_merge_entries_drops_rotated_randoms_keeps_fixed():
    current = ["https://old-random.example.net",
               "https://fixed.example.org"]
    refreshed = ["https://new-random.example.net",
                 "https://fixed.example.org", "http://insecure.example.net"]
    merged = merge_entries(current, refreshed, keep_suffixes=("fixed.",))
    assert merged == ["https://new-random.example.net",
                      "https://fixed.example.org"]


def test_relay_pool_sticky_and_cooldown():
    pool = RelayPool(["https://a.example.net", "https://b.example.net"])
    pool.mark_failure("https://a.example.net", now=1000.0)
    assert pool.ordered(now=1001.0)[0] == "https://b.example.net"
    pool.mark_success("https://b.example.net")
    assert pool.relays[0] == "https://b.example.net"
    # after cooldown expires the failed relay is eligible again
    assert "https://a.example.net" in pool.ordered(now=2000.0)


def test_sign_headers_deterministic_and_secret_free():
    headers = sign_headers("s3cret", "node-a", "GET", "/list?for=node-a",
                           ts=1700000000)
    assert headers["X-Who"] == "node-a"
    assert headers["X-Ts"] == "1700000000"
    assert len(headers["X-Sign"]) == 64
    assert "s3cret" not in "".join(headers.values())


def test_throttle_unlimited_is_noop():
    Throttle(0).wait(10 ** 9)  # must return immediately

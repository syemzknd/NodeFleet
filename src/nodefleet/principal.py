"""Signed dispatch client for one principal (agent) of the bridge.

Each agent signs requests with its own RSA private key, which never leaves
that agent. The relay verifies the signature against the public key in the
principal registry, evaluates the ACL (see nodefleet.acl), and only then
routes the task to a device queue. Results come back on the agent's own
queue, so agents cannot read each other's results unless granted.

Wire format
    Headers: X-Principal, X-Ts (unix seconds), X-Sign (base64)
    Signed string (4 lines, no trailing newline):
        f"{ts}\\n{method}\\n{path}\\n{sha256(body).hexdigest()}"
    Algorithm: RSASSA-PKCS1-v1_5 + SHA-256 (openssl dgst -sha256 -sign).

Generate a keypair locally once, register only the public key:
    openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out agent.key
    openssl pkey -in agent.key -pubout -out agent.pub
"""
import base64
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request


def _pem_key(key_path):
    """Return (path, temp_path_or_None); convert OpenSSH keys to PEM."""
    with open(key_path, "rb") as f:
        head = f.read(64)
    if b"OPENSSH PRIVATE KEY" not in head:
        return key_path, None
    fd, tmp = tempfile.mkstemp(prefix="principal-key-")
    os.close(fd)
    os.chmod(tmp, 0o600)
    shutil.copyfile(key_path, tmp)
    r = subprocess.run(
        ["ssh-keygen", "-p", "-P", "", "-N", "", "-m", "PEM", "-f", tmp],
        capture_output=True)
    if r.returncode != 0:
        os.remove(tmp)
        raise RuntimeError("private key is passphrase-protected or unsupported")
    return tmp, tmp


def sign(key_path, ts, method, path, body):
    """Sign one request; returns base64 signature for the X-Sign header."""
    msg = ("%s\n%s\n%s\n%s" % (
        ts, method, path, hashlib.sha256(body).hexdigest())).encode()
    pem, tmp = _pem_key(key_path)
    try:
        sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", pem],
                             input=msg, capture_output=True, check=True).stdout
    finally:
        if tmp:
            os.remove(tmp)
    return base64.b64encode(sig).decode()


def request(relay, principal, key_path, method, path, body=b"", timeout=60):
    """One signed request to a relay; returns the parsed JSON response."""
    ts = str(int(time.time()))
    req = urllib.request.Request(
        relay.rstrip("/") + path, data=body or None, method=method,
        headers={"X-Principal": principal, "X-Ts": ts,
                 "Content-Type": "application/json",
                 "X-Sign": sign(key_path, ts, method, path, body)})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


class PrincipalClient:
    """Convenience wrapper bound to one principal identity."""

    def __init__(self, relay, principal, key_path):
        self.relay, self.principal, self.key_path = relay, principal, key_path

    def entries(self):
        """Refresh the current relay ingress list (ingress URLs rotate)."""
        return request(self.relay, self.principal, self.key_path,
                       "GET", "/entries")

    def acl_list(self):
        """Show this principal's own role and grants."""
        return request(self.relay, self.principal, self.key_path,
                       "GET", "/acl/list")

    def submit(self, action, params=None, task_id=None):
        """Dispatch one action to a device; ACL decides if it may run."""
        tid = task_id or time.strftime("t%Y%m%d%H%M%S")
        body = json.dumps({"id": tid, "action": action,
                           "params": params or {}}).encode()
        return request(self.relay, self.principal, self.key_path,
                       "POST", "/principal/submit", body)

    def list_queue(self, queue):
        return request(self.relay, self.principal, self.key_path,
                       "GET", "/list?for=" + queue)

    def get(self, item_id):
        return request(self.relay, self.principal, self.key_path,
                       "GET", "/get?id=" + item_id)

    def ack(self, item_id):
        return request(self.relay, self.principal, self.key_path,
                       "POST", "/ack?id=" + item_id)

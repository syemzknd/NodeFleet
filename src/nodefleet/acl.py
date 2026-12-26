"""Multi-master / multi-branch ACL core for multi-agent collaboration.

Model
- Principal: one agent or person. role in {owner, master, branch}; roles are
  data, not code — one-master-many-branch and many-master-many-branch differ
  only in how many principals carry the master role.
- Each principal owns an RSA keypair: the private key never leaves its owner;
  relays and device clients store public keys only.
- Fine-grained grant/deny rules: actions (fnmatch) / queues / path_roots /
  devices / max_rate_kbps / max_concurrency / max_queued / expires_at /
  require_approval. Queue rules give per-agent result-queue isolation.
- Default deny; deny beats grant; disabling or expiring a principal revokes
  it immediately (relays re-read the policy on every request).
- Changing permissions is itself a controlled action: only an owner/master
  holding an acl_admin grant may change policy, and every change/decision can
  be appended to a hash-chained, tamper-evident audit log.
"""
import fnmatch, hashlib, json, os, time

ROLES = {"owner", "master", "branch"}

def _norm_path(p):
    # Normalize Windows/POSIX paths (lowercase, forward slashes); resolve ..
    p = str(p).replace("\\", "/")
    parts = []
    for seg in p.split("/"):
        if seg in ("", "."):
            if not parts and p.startswith("/"):
                parts.append("")
            continue
        if seg == "..":
            if parts and parts[-1] not in ("", "..") and not parts[-1].endswith(":"):
                parts.pop()
            else:
                parts.append(seg)
        else:
            parts.append(seg)
    return "/".join(parts).rstrip("/").lower() or "/"

def _path_under(path, roots):
    if not roots:
        return True
    np = _norm_path(path)
    for r in roots:
        nr = _norm_path(r)
        if np == nr or np.startswith(nr + "/"):
            return True
    return False

def _match_any(value, patterns):
    if not patterns:
        return True
    return any(fnmatch.fnmatchcase(str(value), str(pat)) for pat in patterns)

def _rule_matches(rule, action, queue, path, device, now):
    if rule.get("expires_at") and now > float(rule["expires_at"]):
        return False
    if not _match_any(action, rule.get("actions")):
        return False
    if rule.get("queues") and queue is None and "*" not in rule["queues"]:
        return False
    if queue is not None and not _match_any(queue, rule.get("queues")):
        return False
    if device is not None and not _match_any(device, rule.get("devices")):
        return False
    if path is not None and not _path_under(path, rule.get("path_roots")):
        return False
    return True

def evaluate(policy, principal_id, action, queue=None, path=None,
             device=None, now=None):
    """Return {allow, reason, require_approval, limits..., role}."""
    now = time.time() if now is None else now
    base = {"allow": False, "require_approval": False,
            "max_rate_kbps": None, "max_concurrency": None, "max_queued": None, "role": None}
    pr = (policy.get("principals") or {}).get(principal_id)
    if not pr:
        return dict(base, reason="unknown principal")
    base["role"] = pr.get("role")
    if not pr.get("enabled", True):
        return dict(base, reason="principal disabled (revoked)")
    if pr.get("expires_at") and now > float(pr["expires_at"]):
        return dict(base, reason="principal expired")
    for rule in pr.get("denies") or []:
        if _rule_matches(rule, action, queue, path, device, now):
            return dict(base, reason="explicit deny: " + str(rule.get("note", action)))
    for rule in pr.get("grants") or []:
        if _rule_matches(rule, action, queue, path, device, now):
            return dict(base, allow=True, reason="grant: " + str(rule.get("note", action)),
                        require_approval=bool(rule.get("require_approval")),
                        max_rate_kbps=rule.get("max_rate_kbps"),
                        max_concurrency=rule.get("max_concurrency"),
                        max_queued=rule.get("max_queued"))
    return dict(base, reason="default deny (no grant matches)")

def can_admin(policy, principal_id, now=None):
    d = evaluate(policy, principal_id, "acl_admin", now=now)
    return d["allow"] and d["role"] in ("owner", "master")

def apply_change(policy, actor_id, change, now=None):
    """Apply a permission change; actor must hold acl_admin.
    change.op in grant|deny|revoke_rule|disable|enable|add_principal|
    set_role|set_expiry|set_pubkey. Returns a new policy (input untouched)."""
    now = time.time() if now is None else now
    if not can_admin(policy, actor_id, now=now):
        raise PermissionError("actor %s has no acl_admin" % actor_id)
    policy = json.loads(json.dumps(policy))
    principals = policy.setdefault("principals", {})
    op, target = change.get("op"), change.get("principal")
    if op == "add_principal":
        if target in principals:
            raise ValueError("principal exists")
        role = change.get("role", "branch")
        if role not in ROLES:
            raise ValueError("bad role")
        principals[target] = {"role": role, "enabled": True,
                              "pubkey_pem": change.get("pubkey_pem", ""),
                              "grants": change.get("grants") or [],
                              "denies": change.get("denies") or []}
    elif target not in principals:
        raise ValueError("unknown target principal")
    elif op in ("grant", "deny"):
        principals[target].setdefault(
            "grants" if op == "grant" else "denies", []).append(change["rule"])
    elif op == "revoke_rule":
        lst = principals[target].get(change.get("kind", "grants")) or []
        idx = int(change["index"])
        if not 0 <= idx < len(lst):
            raise ValueError("rule index out of range")
        lst.pop(idx)
    elif op == "disable":
        principals[target]["enabled"] = False
    elif op == "enable":
        principals[target]["enabled"] = True
    elif op == "set_role":
        if change.get("role") not in ROLES:
            raise ValueError("bad role")
        principals[target]["role"] = change["role"]
    elif op == "set_expiry":
        principals[target]["expires_at"] = change.get("expires_at")
    elif op == "set_pubkey":
        pem = str(change.get("pubkey_pem") or "")
        if "BEGIN PUBLIC KEY" not in pem or "PRIVATE KEY" in pem:
            raise ValueError("pubkey_pem must be a PUBLIC KEY pem")
        principals[target]["pubkey_pem"] = pem
    else:
        raise ValueError("unknown op %r" % op)
    policy["version"] = int(policy.get("version", 1)) + 1
    policy["updated_at"] = now
    policy["updated_by"] = actor_id
    return policy

# ---------------- hash-chained audit log ----------------
def audit_append(path, entry):
    prev = ""
    try:
        with open(path, "rb") as f:
            lines = f.read().splitlines()
        if lines:
            prev = json.loads(lines[-1]).get("hash", "")
    except Exception:
        pass
    entry = dict(entry, ts=time.time(), prev=prev)
    raw = json.dumps(entry, sort_keys=True, ensure_ascii=False).encode()
    entry["hash"] = hashlib.sha256(raw).hexdigest()
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry

def audit_verify(path):
    prev, n = "", 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            e = json.loads(line)
            h = e.pop("hash", "")
            if e.get("prev") != prev:
                return False, n
            raw = json.dumps(e, sort_keys=True, ensure_ascii=False).encode()
            if hashlib.sha256(raw).hexdigest() != h:
                return False, n
            prev, n = h, n + 1
    return True, n

def load_policy(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def save_policy(path, policy):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(policy, f, ensure_ascii=False, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)

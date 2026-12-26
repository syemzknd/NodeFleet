import copy
import json
import pathlib

from nodefleet.acl import (apply_change, audit_append, audit_verify,
                           can_admin, evaluate)

EXAMPLE = pathlib.Path(__file__).parent.parent / "examples" / "principals.json"


def policy():
    return json.loads(EXAMPLE.read_text())


def test_full_master_allowed_everywhere():
    d = evaluate(policy(), "agent-a", "write_file", queue="agent-b",
                 path="/anywhere/x", device="desk-pc")
    assert d["allow"] and d["role"] == "master"
    assert d["max_rate_kbps"] == 16384 and d["max_concurrency"] == 4


def test_scoped_master_domain_and_queue_isolation():
    p = policy()
    assert evaluate(p, "agent-b", "write_file", queue="agent-b",
                    path="/srv/agent-b/a.txt", device="desk-pc")["allow"]
    # outside path root
    assert not evaluate(p, "agent-b", "write_file", queue="agent-b",
                        path="/srv/agent-b/../secret", device="desk-pc")["allow"]
    # another agent's queue: explicit deny wins
    assert not evaluate(p, "agent-b", "queue_list", queue="agent-a")["allow"]
    # no permission management
    assert not evaluate(p, "agent-b", "acl_admin")["allow"]
    assert not can_admin(p, "agent-b") and can_admin(p, "agent-a")


def test_default_deny_disabled_and_unknown():
    p = policy()
    assert not evaluate(p, "agent-b", "exec", queue="agent-b")["allow"]
    assert not evaluate(p, "agent-c", "queue_list", queue="agent-c")["allow"]
    assert not evaluate(p, "nobody", "ping")["allow"]


def test_revocation_is_immediate_and_changes_are_audited(tmp_path):
    p = policy()
    p2 = apply_change(p, "agent-a", {"op": "disable", "principal": "agent-b"})
    assert p2["version"] == p["version"] + 1
    assert not evaluate(p2, "agent-b", "ping", queue="agent-b",
                        device="desk-pc")["allow"]
    # input policy untouched
    assert evaluate(p, "agent-b", "ping", queue="agent-b",
                    device="desk-pc")["allow"]
    log = str(tmp_path / "audit.jsonl")
    audit_append(log, {"actor": "agent-a", "op": "disable",
                       "principal": "agent-b"})
    audit_append(log, {"actor": "agent-a", "op": "enable",
                       "principal": "agent-b"})
    ok, n = audit_verify(log)
    assert ok and n == 2


def test_promote_branch_to_master_and_pubkey_guard():
    p = policy()
    p = apply_change(p, "owner", {"op": "set_pubkey", "principal": "agent-c",
                                  "pubkey_pem": "-----BEGIN PUBLIC KEY-----\nx\n-----END PUBLIC KEY-----"})
    p = apply_change(p, "owner", {"op": "set_role", "principal": "agent-c",
                                  "role": "master"})
    p = apply_change(p, "owner", {"op": "enable", "principal": "agent-c"})
    p = apply_change(p, "owner", {"op": "grant", "principal": "agent-c",
                                  "rule": {"actions": ["*"], "queues": ["*"],
                                           "devices": ["*"]}})
    assert evaluate(p, "agent-c", "anything", queue="agent-a")["allow"]
    try:
        apply_change(p, "owner", {"op": "set_pubkey", "principal": "agent-c",
                                  "pubkey_pem": "-----BEGIN PRIVATE KEY-----"})
        raise AssertionError("private key accepted")
    except ValueError:
        pass
    try:
        apply_change(copy.deepcopy(p), "agent-b",
                     {"op": "disable", "principal": "agent-a"})
        raise AssertionError("non-admin changed policy")
    except PermissionError:
        pass

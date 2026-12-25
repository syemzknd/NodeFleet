"""NodeFleet bridge planner.

A deterministic, dependency-free control plane for a *personal fleet*:
a cloud agent, a local PC, a home server, a cloud VM, a GPU box.

This module does not execute anything remotely. It answers three questions
an agent must answer before it touches another machine:

1. What do I own?            -> :func:`inventory`
2. Where should this run?    -> :func:`plan_job` / :func:`plan_fleet`
3. How does the data move?    -> :func:`plan_transfer`

Every placement comes with human-readable reasons and explicit rejections,
so an agent (or its owner) can audit the decision before any adapter runs it.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

NODE_KINDS = ("cloud-agent", "local-pc", "server", "cloud-vm", "gpu-box", "nas", "other")
TRUST_LEVELS = ("owner", "trusted", "untrusted")


@dataclass
class Node:
    """One machine in the fleet and what it can offer."""

    id: str
    kind: str = "other"                 # see NODE_KINDS
    name: str = ""
    online: bool = True
    cpu_cores: float = 0
    memory_gb: float = 0
    disk_free_gb: float = 0
    gpu_vram_gb: float = 0
    labels: list = field(default_factory=list)      # e.g. ["windows", "docker", "browser"]
    data_labels: list = field(default_factory=list)  # datasets already on this node
    internet: bool = True
    latency_ms: float | None = None     # typical round-trip from the agent
    cost_per_hour: float = 0.0          # 0 for machines you already own
    trust: str = "owner"                # owner | trusted | untrusted
    max_concurrent_jobs: int = 4

    @classmethod
    def from_dict(cls, d: dict) -> "Node":
        known = {f for f in cls.__dataclass_fields__}
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"node {d.get('id')!r}: unknown fields {sorted(unknown)}")
        node = cls(**d)
        if node.kind not in NODE_KINDS:
            raise ValueError(f"node {node.id!r}: kind must be one of {NODE_KINDS}")
        if node.trust not in TRUST_LEVELS:
            raise ValueError(f"node {node.id!r}: trust must be one of {TRUST_LEVELS}")
        return node


@dataclass
class Job:
    """A unit of work an agent wants placed somewhere in the fleet."""

    id: str
    cpu_cores: float = 1
    memory_gb: float = 1
    disk_gb: float = 0
    gpu_vram_gb: float = 0
    labels: list = field(default_factory=list)   # required node labels
    data_label: str | None = None                # dataset the job must sit next to
    needs_internet: bool = False
    max_latency_ms: float | None = None
    max_cost_per_hour: float | None = None
    min_trust: str = "trusted"                   # never run private work on untrusted nodes
    prefer_kinds: list = field(default_factory=list)
    avoid_kinds: list = field(default_factory=list)
    duration_minutes: float = 30

    @classmethod
    def from_dict(cls, d: dict) -> "Job":
        known = {f for f in cls.__dataclass_fields__}
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"job {d.get('id')!r}: unknown fields {sorted(unknown)}")
        job = cls(**d)
        if job.min_trust not in TRUST_LEVELS:
            raise ValueError(f"job {job.id!r}: min_trust must be one of {TRUST_LEVELS}")
        return job


def _trust_rank(level: str) -> int:
    return TRUST_LEVELS.index(level)  # lower is more trusted


def _rejections(node: Node, job: Job, reserved: dict) -> list[str]:
    """Hard constraints. A node failing any of these cannot take the job."""
    why = []
    if not node.online:
        why.append("offline")
    if node.kind in job.avoid_kinds:
        why.append(f"kind {node.kind} avoided by job")
    if _trust_rank(node.trust) > _trust_rank(job.min_trust):
        why.append(f"trust {node.trust} below required {job.min_trust}")
    missing = [l for l in job.labels if l not in node.labels]
    if missing:
        why.append(f"missing labels {missing}")
    if job.needs_internet and not node.internet:
        why.append("no internet egress")
    if job.max_latency_ms is not None and (node.latency_ms is None or node.latency_ms > job.max_latency_ms):
        why.append(f"latency {node.latency_ms}ms over budget {job.max_latency_ms}ms")
    if job.max_cost_per_hour is not None and node.cost_per_hour > job.max_cost_per_hour:
        why.append(f"cost ${node.cost_per_hour}/h over budget ${job.max_cost_per_hour}/h")
    free = {
        "cpu_cores": node.cpu_cores - reserved.get("cpu_cores", 0),
        "memory_gb": node.memory_gb - reserved.get("memory_gb", 0),
        "disk_free_gb": node.disk_free_gb - reserved.get("disk_gb", 0),
        "gpu_vram_gb": node.gpu_vram_gb - reserved.get("gpu_vram_gb", 0),
    }
    need = {"cpu_cores": job.cpu_cores, "memory_gb": job.memory_gb,
            "disk_free_gb": job.disk_gb, "gpu_vram_gb": job.gpu_vram_gb}
    for key, amount in need.items():
        if amount > free[key]:
            why.append(f"needs {amount} {key}, only {round(free[key], 2)} free")
    if reserved.get("jobs", 0) >= node.max_concurrent_jobs:
        why.append(f"at concurrency limit {node.max_concurrent_jobs}")
    return why


def _score(node: Node, job: Job) -> tuple[float, list[str]]:
    """Soft preferences among nodes that passed every hard constraint."""
    score, reasons = 0.0, []
    if job.data_label and job.data_label in node.data_labels:
        score += 50
        reasons.append(f"data '{job.data_label}' already on this node (no transfer)")
    if node.kind in job.prefer_kinds:
        score += 20
        reasons.append(f"preferred kind {node.kind}")
    if node.cost_per_hour == 0:
        score += 15
        reasons.append("already-owned hardware, zero marginal cost")
    else:
        penalty = min(node.cost_per_hour * 10, 20)
        score -= penalty
        reasons.append(f"metered at ${node.cost_per_hour}/h")
    if node.latency_ms is not None:
        score += max(0.0, 10 - node.latency_ms / 50)
        reasons.append(f"{node.latency_ms}ms round-trip")
    # Prefer the smallest node that comfortably fits: keep big iron free.
    headroom = (node.cpu_cores / max(job.cpu_cores, 0.1)) + (node.memory_gb / max(job.memory_gb, 0.1))
    score += max(0.0, 10 - headroom)
    reasons.append(f"{node.cpu_cores} cores / {node.memory_gb}GB RAM / {node.disk_free_gb}GB free disk")
    if node.gpu_vram_gb:
        reasons.append(f"{node.gpu_vram_gb}GB GPU VRAM")
    return round(score, 2), reasons


def plan_job(nodes: list[Node], job: Job, reserved: dict | None = None) -> dict:
    """Place one job. Returns the winner, ranked alternatives and rejections."""
    reserved = reserved or {}
    ranked, rejected = [], []
    for node in nodes:
        why = _rejections(node, job, reserved.get(node.id, {}))
        if why:
            rejected.append({"node_id": node.id, "reasons": why})
        else:
            score, reasons = _score(node, job)
            ranked.append({"node_id": node.id, "kind": node.kind, "score": score, "reasons": reasons})
    ranked.sort(key=lambda r: (-r["score"], r["node_id"]))
    chosen = ranked[0] if ranked else None
    est_cost = None
    if chosen:
        node = next(n for n in nodes if n.id == chosen["node_id"])
        est_cost = round(node.cost_per_hour * job.duration_minutes / 60, 4)
    return {
        "job_id": job.id,
        "status": "placed" if chosen else "unplaceable",
        "node_id": chosen["node_id"] if chosen else None,
        "score": chosen["score"] if chosen else None,
        "reasons": chosen["reasons"] if chosen else [],
        "estimated_cost_usd": est_cost,
        "alternatives": ranked[1:],
        "rejected": rejected,
    }


def plan_fleet(nodes: list[Node], jobs: list[Job]) -> dict:
    """Place many jobs, reserving capacity as each placement lands.

    Jobs are placed largest-first (memory, then CPU) so big jobs are not
    starved by a pile of small ones. The plan is a proposal: nothing runs
    until an execution adapter (SSH, agent queue, cloud API) applies it.
    """
    reserved: dict[str, dict] = {}
    placements = []
    for job in sorted(jobs, key=lambda j: (-j.memory_gb, -j.cpu_cores, j.id)):
        plan = plan_job(nodes, job, reserved)
        placements.append(plan)
        if plan["node_id"]:
            r = reserved.setdefault(plan["node_id"], {"jobs": 0})
            r["jobs"] += 1
            r["cpu_cores"] = r.get("cpu_cores", 0) + job.cpu_cores
            r["memory_gb"] = r.get("memory_gb", 0) + job.memory_gb
            r["disk_gb"] = r.get("disk_gb", 0) + job.disk_gb
            r["gpu_vram_gb"] = r.get("gpu_vram_gb", 0) + job.gpu_vram_gb
    placed = [p for p in placements if p["status"] == "placed"]
    return {
        "schema_version": "1.0",
        "placements": placements,
        "summary": {
            "jobs": len(jobs),
            "placed": len(placed),
            "unplaceable": len(jobs) - len(placed),
            "estimated_cost_usd": round(sum(p["estimated_cost_usd"] or 0 for p in placed), 4),
            "reserved": reserved,
        },
    }


def inventory(nodes: list[Node]) -> dict:
    """Fleet-wide totals an agent can quote before promising anything."""
    online = [n for n in nodes if n.online]
    return {
        "nodes": len(nodes),
        "online": len(online),
        "by_kind": {k: sum(1 for n in online if n.kind == k) for k in NODE_KINDS if any(n.kind == k for n in online)},
        "total_cpu_cores": sum(n.cpu_cores for n in online),
        "total_memory_gb": sum(n.memory_gb for n in online),
        "total_disk_free_gb": sum(n.disk_free_gb for n in online),
        "total_gpu_vram_gb": sum(n.gpu_vram_gb for n in online),
        "labels": sorted({l for n in online for l in n.labels}),
        "datasets": sorted({d for n in online for d in n.data_labels}),
    }


def plan_transfer(size_bytes: int, chunk_mb: float = 38, rate_mbps: float = 32,
                  source: str = "", target: str = "") -> dict:
    """Plan a resumable, verifiable file move between two nodes.

    Splits the payload into fixed-size chunks with a manifest the receiver
    can verify chunk-by-chunk (SHA-256 per chunk, filled in while sending),
    so a dropped connection resumes instead of restarting, and a corrupted
    chunk is re-sent alone instead of poisoning the whole transfer.
    """
    if size_bytes < 0 or chunk_mb <= 0 or rate_mbps <= 0:
        raise ValueError("size_bytes >= 0, chunk_mb > 0 and rate_mbps > 0 required")
    chunk_bytes = int(chunk_mb * 1024 * 1024)
    count = math.ceil(size_bytes / chunk_bytes) if size_bytes else 0
    chunks = []
    for i in range(count):
        start = i * chunk_bytes
        chunks.append({
            "index": i,
            "offset": start,
            "bytes": min(chunk_bytes, size_bytes - start),
            "sha256": None,  # filled by the sender, verified by the receiver
        })
    manifest_id = hashlib.sha256(f"{source}->{target}:{size_bytes}:{chunk_bytes}".encode()).hexdigest()[:16]
    return {
        "manifest_id": manifest_id,
        "source": source,
        "target": target,
        "total_bytes": size_bytes,
        "chunk_bytes": chunk_bytes,
        "chunk_count": count,
        "estimated_seconds": round(size_bytes * 8 / (rate_mbps * 1_000_000), 1) if size_bytes else 0,
        "resume": "receiver acks each verified chunk; sender re-sends only missing/corrupt chunks",
        "chunks": chunks,
    }

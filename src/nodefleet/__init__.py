"""NodeFleet — one bridge between a cloud agent and every machine you own.

Inventory a personal fleet (cloud agent, local PC, servers, cloud VMs,
GPU boxes), plan where jobs should run with auditable reasons, plan
chunked verifiable transfers, and fetch public sources in tiers with
incremental dedup. Zero runtime dependencies.
"""
from .bridge import Job, Node, inventory, plan_fleet, plan_job, plan_transfer

__version__ = "0.2.0"
__all__ = ["Job", "Node", "inventory", "plan_fleet", "plan_job", "plan_transfer", "__version__"]

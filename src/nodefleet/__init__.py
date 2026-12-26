"""NodeFleet — one bridge for many agents across many devices.

NodeFleet bridges all your devices so your cloud agent's work automatically
runs on the machine that already has the data, the apps, or the spare
compute. It primarily serves multi-agent collaboration on many devices:
several agents share one fleet of local PCs, servers, NAS boxes, cloud VMs
and GPU rigs, each dispatching signed tasks under a fine-grained,
multi-master ACL, with auditable placement and verified transfers.
Zero runtime dependencies.
"""
from .acl import apply_change, audit_append, audit_verify, can_admin, evaluate
from .bridge import Job, Node, inventory, plan_fleet, plan_job, plan_transfer
from .principal import PrincipalClient, sign

__version__ = "0.4.0"
__all__ = ["Job", "Node", "inventory", "plan_fleet", "plan_job",
           "plan_transfer", "evaluate", "can_admin", "apply_change",
           "audit_append", "audit_verify", "PrincipalClient", "sign",
           "__version__"]

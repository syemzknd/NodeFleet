import json
import sys

sys.path.insert(0, "src")
from nodefleet import Job, Node, inventory, plan_fleet, plan_job, plan_transfer
from nodefleet.cli import main

FLEET = json.load(open("examples/fleet.json", encoding="utf-8"))
NODES = [Node.from_dict(n) for n in FLEET["nodes"]]


def test_data_locality_wins():
    job = Job(id="transcode", cpu_cores=8, memory_gb=8, disk_gb=50,
              data_label="photo-archive", min_trust="owner")
    plan = plan_job(NODES, job)
    assert plan["node_id"] == "desk-pc"
    assert any("already on this node" in r for r in plan["reasons"])


def test_gpu_job_goes_to_gpu_box_with_cost():
    job = Job(id="train", cpu_cores=8, memory_gb=32, gpu_vram_gb=40,
              labels=["cuda"], max_cost_per_hour=2.0, duration_minutes=180)
    plan = plan_job(NODES, job)
    assert plan["node_id"] == "gpu-cloud"
    assert plan["estimated_cost_usd"] == 5.4
    rejected = {r["node_id"] for r in plan["rejected"]}
    assert "desk-pc" in rejected and "cloud-agent" in rejected


def test_untrusted_never_gets_private_work():
    nodes = [Node(id="sketchy", kind="cloud-vm", cpu_cores=64, memory_gb=256,
                  disk_free_gb=1000, trust="untrusted")]
    plan = plan_job(nodes, Job(id="private", min_trust="owner"))
    assert plan["status"] == "unplaceable" and plan["node_id"] is None


def test_plan_fleet_reserves_capacity():
    jobs = [Job.from_dict(j) for j in FLEET["jobs"]]
    result = plan_fleet(NODES, jobs)
    assert result["summary"]["placed"] == 4
    by_job = {p["job_id"]: p["node_id"] for p in result["placements"]}
    assert by_job["windows-only-tool"] == "desk-pc"
    assert by_job["train-small-model"] == "gpu-cloud"


def test_inventory_totals():
    inv = inventory(NODES)
    assert inv["online"] == 5
    assert inv["total_gpu_vram_gb"] == 80
    assert "photo-archive" in inv["datasets"]


def test_transfer_plan_chunks_and_resume():
    plan = plan_transfer(100 * 1024 * 1024, chunk_mb=38, rate_mbps=32,
                         source="desk-pc", target="home-server")
    assert plan["chunk_count"] == 3
    assert sum(c["bytes"] for c in plan["chunks"]) == 100 * 1024 * 1024
    assert plan["chunks"][0]["sha256"] is None
    assert plan_transfer(0)["chunk_count"] == 0


def test_cli_plan_runs(capsys):
    assert main(["plan", "examples/fleet.json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["summary"]["placed"] == 4

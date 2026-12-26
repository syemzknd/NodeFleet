<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — one bridge across all your devices" width="100%">

# NodeFleet

**NodeFleet bridges all your devices so your cloud agent's work automatically
runs on the machine that already has the data, the apps, or the spare compute.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-2de6dc?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-2de6dc?style=flat-square)](LICENSE)
[![Zero dependencies](https://img.shields.io/badge/runtime%20deps-zero-2de6dc?style=flat-square)](#quick-start)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange?style=flat-square)](#project-status)

[Why](#why-a-bridge) · [What it does](#what-it-does) · [Quick start](#quick-start) · [How placement works](#how-placement-works) · [Security](#security-model) · [Roadmap](#roadmap)

</div>

---

## Why a bridge

Your cloud agent can think, but it can't reach your machines. Your local PC
has the files and the logged-in apps, your server/NAS is always on with cheap
storage, and cloud/GPU boxes have burst compute — metered by the hour. Without
a bridge, work lands on whichever machine received it, not the right one:
transcoding on 4 cloud cores, renting a GPU while your own sits idle, copying
4 GB three times because nobody remembered where it already lived.

NodeFleet is that bridge — **not another agent**. You describe every device
once (cores, RAM, free disk, GPU VRAM, labels, datasets, latency, cost,
trust); every job is then placed on the machine that already has:

- 🗂️ **the data** — move the job to the dataset, not gigabytes to the job;
- 🖥️ **the apps** — Windows-only tools, desktop software, logged-in sessions
  stay on the PC that has them;
- ⚡ **the spare compute** — idle owned hardware first, metered cloud only
  when local capacity can't fit, with the estimated bill shown up front.

> [!IMPORTANT]
> NodeFleet is a **planner**, not a remote shell. It proposes placements and
> transfer plans with auditable reasons; execution adapters (SSH, agent
> queues, cloud APIs) apply them. Nothing here logs into your machines.

## What it does

- **Fleet inventory** — one JSON file describes every node; `inventory`
  totals cores, RAM, free disk, GPU VRAM, labels and datasets.
- **Auditable placement** — hard constraints first (capacity, labels, trust,
  latency, cost ceiling), then soft scoring (data locality, preferred kinds,
  zero marginal cost, latency, right-sizing). Every decision ships with
  reasons; every rejected node says why.
- **Capacity reservation** — many jobs placed largest-first, reserving
  CPU/RAM/disk/VRAM as it goes, so nodes are never over-committed.
- **Transfer planning** — chunked, resumable, per-chunk SHA-256 manifests;
  a dropped connection resumes, a corrupt chunk is re-sent alone.
- **Resilient relay pull** — optional adapter (`nodefleet.relay_pull`):
  multiple ingress URLs with health scoring and stale-entry eviction,
  Range resume, size + SHA-256 verification before ack, parallel chunks
  under one shared rate limit, HMAC-signed requests.
- **Tiered source fetching** — official API/RSS → self-hosted RSSHub → plain
  fetch, incremental dedup, one unified JSON schema for the agent.
- **Zero runtime dependencies** — Python 3.10+ standard library only.

## Architecture

<img src="docs/assets/architecture.png" alt="NodeFleet architecture: cloud agent, local PC, servers and GPU cloud around one planning core" width="100%">

```mermaid
flowchart LR
    A[☁️ Cloud agent] -->|job + requirements| N[⬢ NodeFleet bridge]
    N -->|placement + reasons| A
    N -.->|adapter: SSH / queue / API| P[🖥️ Local PC]
    N -.->|adapter| S[▦ Server / NAS / VM]
    N -.->|adapter| G[⚡ GPU cloud]
    P <-->|chunked, verified transfer| S
```

## Quick start

```bash
git clone https://github.com/syemzknd/NodeFleet.git
cd NodeFleet
python -m pip install -e .        # or skip installing: PYTHONPATH=src
```

```bash
nodefleet inventory examples/fleet.json   # what your fleet offers
nodefleet plan examples/fleet.json        # place jobs (proposal only)
nodefleet transfer --bytes 4294967296 --chunk-mb 38 --rate-mbps 32 \
  --source desk-pc --target home-server   # plan a verified data move
nodefleet fetch examples/config.json --db state.sqlite3 --out batch.json
```

A placement looks like this — note *why* this machine won:

```jsonc
{
  "job_id": "transcode-photo-archive",
  "status": "placed",
  "node_id": "desk-pc",
  "reasons": [
    "data 'photo-archive' already on this node (no transfer)",
    "already-owned hardware, zero marginal cost",
    "80ms round-trip",
    "16 cores / 16GB RAM / 400GB free disk"
  ],
  "estimated_cost_usd": 0.0
}
```

Without installing, every command works as
`PYTHONPATH=src python -m nodefleet.cli …`. The legacy
`unified-info-fetcher config.json` entry point still works.

## How placement works

**Hard constraints** — fail any, and the node is rejected with the reason
recorded: online, trust at or above the job's `min_trust`, all required
labels present (`windows`, `cuda`, `docker`, …), internet egress when needed,
latency/cost within budget, enough free capacity after earlier reservations,
below the concurrency limit.

**Soft scoring** — among surviving nodes, in order of weight:

1. **Data locality** — the dataset is already there; the cheapest transfer is none.
2. **Preferred kinds** — always-on jobs stay on the agent or server.
3. **Zero marginal cost** — hardware you own beats metered cloud.
4. **Low latency** — interactive work stays close.
5. **Right-sizing** — smallest node that fits, keeping big iron free.

Ties break deterministically by node id: same fleet + jobs, same plan —
easy to diff, review and test.

## Configuration

One JSON file describes the fleet; see
[`examples/fleet.json`](examples/fleet.json). Nodes declare identity
(`id`/`kind`: `cloud-agent`, `local-pc`, `server`, `cloud-vm`, `gpu-box`,
`nas`), capacity (`cpu_cores`, `memory_gb`, `disk_free_gb`, `gpu_vram_gb`),
capabilities (`labels`, `data_labels`), and terms (`latency_ms`,
`cost_per_hour`, `trust`, `online`, `max_concurrent_jobs`). Jobs declare
requirements, required `labels`/`data_label`, budgets (`max_latency_ms`,
`max_cost_per_hour`), `min_trust`, kind preferences and `duration_minutes`
for cost estimation.

Fetch sources live in [`examples/config.json`](examples/config.json)
(`tier`, `kind`: `rss`/`rsshub`/`api`/`fetch`, `url` or RSSHub `route`).
Use the lowest tier that works, respect each source's terms, `robots.txt`
and rate limits, and never bypass login or paywalls. RSSHub is AGPL-3.0
and must be self-hosted by you.

## Security model

- **Planner, not executor** — no SSH client, no remote shell, no credential
  handling. Adapters you write decide how a plan is applied.
- **Trust is a hard constraint** — private work (`min_trust: "owner"`) never
  lands on `trusted`/`untrusted` nodes, however big they are.
- **No secrets in config** — fleet files describe capacity, not access.
  The relay adapter reads its signing secret from a local config file or
  `NODEFLEET_RELAY_SECRET`; keep that file out of version control
  (see `examples/relay-pull.json` for the secret-free shape).
- **Approval stays with you** — plans are proposals; anything that spends
  money, publishes, or leaves the fleet is yours to confirm.

## Project status

Alpha (`0.3.0`). Planner, inventory, transfer planning, relay pull adapter
and fetch engine are
implemented and tested; execution adapters are intentionally out of scope
for the core. Previously published as `unified-info-fetcher`; the old
package name and CLI remain as a compatibility alias.

## Roadmap

- [ ] Node heartbeat agent (live capacity instead of hand-written numbers)
- [ ] Execution adapters: SSH, agent task queues, cloud APIs — allowlist-first
- [x] Relay pull adapter: per-chunk ack/resume, ingress health scoring
- [ ] Transfer executor wiring plans to adapters end-to-end
- [ ] ETag / If-Modified-Since conditional fetching; near-duplicate merging
- [ ] L3 rendered fetching via self-hosted Crawl4AI (Apache-2.0)

## Tests

```bash
python -m pytest -q
```

## Contributing

Issues and pull requests are welcome. Keep the core dependency-free, keep
placement deterministic, and add a test for every scheduling rule you
change. See [CHANGELOG.md](CHANGELOG.md) for release history.

## License

[MIT](LICENSE) © 2026 syemzknd

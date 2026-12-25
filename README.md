<div align="center">

<img src="docs/assets/banner.png" alt="NodeFleet — one bridge between your cloud agent and every machine you own" width="100%">

# NodeFleet

**NodeFleet is the bridge between your cloud agent and every machine you own — local PCs, home servers, NAS boxes, cloud VMs and GPU rigs — so work and data can move to the device that already has the files, the apps, or the spare compute.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-2de6dc?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-2de6dc?style=flat-square)](LICENSE)
[![Zero dependencies](https://img.shields.io/badge/runtime%20deps-zero-2de6dc?style=flat-square)](#quick-start)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange?style=flat-square)](#project-status)

[Why](#why-nodefleet) · [Quick start](#quick-start) · [How placement works](#how-placement-works) · [Use cases](#use-cases) · [Configuration](#configuration) · [Security model](#security-model) · [Roadmap](#roadmap)

</div>

---

## Why NodeFleet

A modern personal setup is already a small fleet — it just doesn't act like one:

| Machine | Strength | Weakness |
|---|---|---|
| ☁️ **Cloud agent** | Always on, reasons, talks to you | Small CPU/RAM, tiny disk, no local apps |
| 🖥️ **Local PC** | Big disks, logged-in apps, your files | Sleeps, shares your mouse and bandwidth |
| ▦ **Home server / NAS** | Always on, cheap bulk storage, Docker | Modest CPU, no GPU |
| ⚡ **Cloud VM / GPU box** | Burst compute, serious VRAM | Metered by the hour, data must travel |

Work constantly lands on the wrong machine: the agent tries to transcode on 4 cores,
a training job rents a GPU while your own sits idle, a 4 GB dataset gets copied
three times because nobody remembered where it already lived.

### Why a bridge is needed

- **The cloud agent can't reach your local machines.** It lives in the cloud and
  can reason and talk to you, but it normally cannot enter your local PC or LAN
  server, nor use the logged-in apps and files that only exist there.
- **Resources are scattered and idle.** Your PC has the big disks and desktop
  apps, the server/NAS is always on with cheap storage, cloud/GPU machines are
  powerful but metered. Without a bridge, tasks land on whichever machine
  happened to receive them — not the right one.
- **Move the job to the data, not the data to the job.** If a dataset already
  lives on a node, the work should go there instead of copying gigabytes.
  When data truly must move, it should travel in verified, resumable chunks.
- **Clear safety boundaries.** The bridge only connects devices you authorize;
  private work stays on trusted nodes, secrets never enter config files, and
  anything that spends money or publishes still needs your confirmation.

**NodeFleet is that bridge — not another agent.** The agent understands the
request and proposes the work; NodeFleet is the connection layer that makes
your scattered devices discoverable, inventoried and schedulable as one fleet.
Describe the fleet once — cores, RAM, free disk, GPU VRAM, labels, datasets,
latency, cost, trust — and every job gets placed deterministically, with
human-readable reasons and explicit rejections you can audit *before* anything runs.

> [!IMPORTANT]
> NodeFleet is a **planner**, not a remote shell. It proposes placements and
> transfer plans; execution adapters (SSH, agent queues, cloud APIs) apply them.
> Nothing in this package logs into your machines or runs code on them.

## What it does

- 🗂️ **Fleet inventory** — one JSON file describes every node; `inventory` totals
  cores, RAM, free disk, GPU VRAM, labels and datasets across online nodes.
- 🎯 **Auditable placement** — hard constraints first (capacity, labels, trust,
  latency, cost ceiling, data locality), then soft scoring (already-owned
  hardware, preferred kinds, latency, right-sizing). Every decision ships with
  reasons; every rejected node says why.
- 🧮 **Capacity reservation** — `plan_fleet` places many jobs largest-first and
  reserves CPU/RAM/disk/VRAM as it goes, so jobs don't over-commit a node.
- 💸 **Cost awareness** — metered nodes carry `cost_per_hour`; plans estimate
  total spend and respect per-job budget ceilings.
- 📦 **Transfer planning** — chunked, resumable, per-chunk SHA-256 manifests for
  moving data between nodes; a dropped connection resumes, a corrupt chunk is
  re-sent alone.
- 📰 **Tiered source fetching** — the original engine: official API/RSS (L0),
  self-hosted RSSHub (L1), plain fetch (L2), incremental dedup, one unified
  JSON schema. Fresh information for the agent, without re-reading yesterday's.
- 🪶 **Zero runtime dependencies** — Python 3.10+ standard library only. Clone
  and run; nothing to install, nothing phoning home.

## Architecture

<img src="docs/assets/architecture.png" alt="NodeFleet architecture: cloud agent, local PC, servers and GPU cloud around one planning core" width="100%">

```mermaid
flowchart LR
    A[☁️ Cloud agent] -->|job + requirements| N[⬢ NodeFleet planner]
    N -->|placement + reasons| A
    N -.->|adapter: SSH / queue / API| P[🖥️ Local PC]
    N -.->|adapter| S[▦ Server / NAS / VM]
    N -.->|adapter| G[⚡ GPU cloud]
    P <-->|chunked, verified transfer| S
```

## Quick start

```bash
git clone https://github.com/syemzknd/unified-info-fetcher.git
cd unified-info-fetcher
python -m pip install -e .        # or skip installing: PYTHONPATH=src
```

**1. See what your fleet offers**

```bash
nodefleet inventory examples/fleet.json
```

**2. Place jobs onto nodes** (proposal only — nothing executes)

```bash
nodefleet plan examples/fleet.json
```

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
  // …alternatives and per-node rejections included in the full output
}
```

**3. Plan a data move between nodes**

```bash
nodefleet transfer --bytes 4294967296 --chunk-mb 38 --rate-mbps 32 \
  --source desk-pc --target home-server
```

**4. Fetch public sources for the agent** (tiered, deduped, unified JSON)

```bash
nodefleet fetch examples/config.json --db state.sqlite3 --out batch.json
# run it again: stats.new drops to 0 for unchanged sources
```

Without installing, every command works as `PYTHONPATH=src python -m nodefleet.cli …`.
The legacy `unified-info-fetcher config.json` entry point still works and is
equivalent to `nodefleet fetch config.json`.

## How placement works

**Hard constraints** — a node failing any of these is rejected, with the reason recorded:

- online, kind not avoided, trust level at or above the job's `min_trust`
- all required labels present (e.g. `windows`, `cuda`, `docker`, `desktop-apps`)
- internet egress when the job needs it
- latency and hourly cost within the job's budgets
- enough *free* CPU / RAM / disk / GPU VRAM after earlier reservations
- below the node's concurrency limit

**Soft scoring** — among surviving nodes, NodeFleet prefers, in order of weight:

1. **Data locality** — the dataset is already there; the cheapest transfer is none.
2. **Preferred kinds** — e.g. keep always-on jobs on the agent or server.
3. **Zero marginal cost** — hardware you own beats metered cloud.
4. **Low latency** — interactive work stays close.
5. **Right-sizing** — the smallest node that comfortably fits, keeping big iron free.

Ties break deterministically by node id, so the same fleet and jobs always
produce the same plan — easy to diff, review and test.

## Use cases

- 🤖 **Cloud agent + desk PC** — the agent plans and chats from the cloud;
  downloads, transcoding, Windows-only tools and anything touching local files
  are placed on the PC, where the data already is.
- 🏠 **Homelab scheduling** — nightly backups and Docker jobs to the server,
  bursty builds to whichever node is idle, nothing over-committed.
- 🎓 **GPU budgeting** — training jobs carry a cost ceiling; the planner only
  rents the GPU box when local VRAM can't fit the job, and tells you the
  estimated bill before you approve.
- 🔁 **Dataset logistics** — before copying 4 GB anywhere, check `data_labels`:
  if a node already holds the dataset, the job moves instead of the data.
- 📰 **Agent information diet** — tiered fetching (official API/RSS → RSSHub →
  plain fetch) with incremental dedup feeds the agent only what's new.

## Configuration

One JSON file describes the fleet; see [`examples/fleet.json`](examples/fleet.json).

<details>
<summary><strong>Node fields</strong></summary>

| Field | Meaning |
|---|---|
| `id`, `kind`, `name` | Identity; kind is one of `cloud-agent`, `local-pc`, `server`, `cloud-vm`, `gpu-box`, `nas`, `other` |
| `cpu_cores`, `memory_gb`, `disk_free_gb`, `gpu_vram_gb` | Capacity the planner may reserve |
| `labels` | Capabilities, e.g. `windows`, `cuda`, `docker`, `browser`, `always-on` |
| `data_labels` | Datasets already stored on this node |
| `internet`, `latency_ms` | Egress and typical round-trip from the agent |
| `cost_per_hour` | `0` for owned hardware; metered price otherwise |
| `trust` | `owner` / `trusted` / `untrusted` |
| `online`, `max_concurrent_jobs` | Availability and concurrency cap |

</details>

<details>
<summary><strong>Job fields</strong></summary>

| Field | Meaning |
|---|---|
| `id` | Job name |
| `cpu_cores`, `memory_gb`, `disk_gb`, `gpu_vram_gb` | Resource requirements |
| `labels`, `data_label` | Required capabilities; dataset to sit next to |
| `needs_internet`, `max_latency_ms`, `max_cost_per_hour` | Budgets |
| `min_trust` | Lowest trust allowed to run this job (default `trusted`) |
| `prefer_kinds`, `avoid_kinds` | Soft/hard kind preferences |
| `duration_minutes` | Used for cost estimation |

</details>

Fetch sources are configured separately in [`examples/config.json`](examples/config.json):
each source declares `id`, `tier`, `kind` (`rss` / `rsshub` / `api` / `fetch`)
and `url` or RSSHub `route`. Use the lowest tier that works, respect each
source's terms, `robots.txt` and rate limits, and never bypass login or paywalls.
RSSHub is AGPL-3.0 and must be self-hosted by you.

## Security model

- **Planner, not executor.** This package contains no SSH client, no remote
  shell, no credential handling. Adapters you write decide how a plan is applied.
- **Trust is a hard constraint.** Private work (`min_trust: "owner"`) is never
  placed on `trusted`/`untrusted` nodes, however big they are.
- **No secrets in config.** Fleet files describe capacity, not access. Keep
  keys and tokens in your own environment or secret store — never in git.
- **Approval stays with you.** Plans are proposals with reasons attached;
  anything that spends money, publishes, or leaves the fleet is yours to confirm.

## Project status

Alpha (`0.2.0`). The planner, inventory, transfer planning and fetch engine are
implemented and tested; execution adapters are intentionally out of scope for
the core and land as separate, opt-in modules. The project was previously
published as `unified-info-fetcher`; the old package name and CLI remain as a
compatibility alias.

## Roadmap

- [ ] Node heartbeat agent (live capacity instead of hand-written numbers)
- [ ] Execution adapters: SSH, agent task queues, cloud APIs — allowlist-first
- [ ] Transfer executor with per-chunk ack/resume over the planned manifest
- [ ] ETag / If-Modified-Since conditional fetching; near-duplicate merging
- [ ] L3 rendered fetching via self-hosted Crawl4AI (Apache-2.0)

## Tests

```bash
python -m pytest -q
```

## Contributing

Issues and pull requests are welcome. Keep the core dependency-free, keep
placement deterministic, and add a test for every scheduling rule you change.
See [CHANGELOG.md](CHANGELOG.md) for release history.

## License

[MIT](LICENSE) © 2026 syemzknd

# Changelog

## 0.2.0 — NodeFleet

- Repositioned from a standalone fetcher to a personal-fleet bridge:
  cloud agent, local PC, servers, cloud VMs and GPU boxes in one inventory.
- New `nodefleet` package and CLI: `inventory`, `plan`, `transfer`, `fetch`.
- Deterministic, auditable job placement: hard constraints (capacity, labels,
  trust, latency, cost ceiling), soft scoring (data locality, owned hardware,
  latency, right-sizing), capacity reservation across many jobs.
- Chunked, resumable, per-chunk SHA-256 transfer planning between nodes.
- Formal README with banner/architecture artwork; `examples/fleet.json`.
- `unified_info_fetcher` package and CLI kept as a compatibility alias.

## 0.1.0 — unified-info-fetcher

- Tiered public-source fetching (official API/RSS, self-hosted RSSHub, plain
  fetch) with incremental dedup and unified JSON output.

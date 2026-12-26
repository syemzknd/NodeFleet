# Changelog

## 0.3.0 — resilient relay pull

- New optional adapter `nodefleet.relay_pull`, distilled from operating a
  personal device bridge: multi-ingress relay pool with health scoring
  (sticky last-good, failure cooldown), server-verified ingress refresh
  that evicts rotated stale hostnames, Range-resume downloads, size +
  SHA-256 verification before acknowledgement, parallel chunks under one
  shared rate limit (16 MiB/s, 4 parallel by default), HMAC-signed
  requests with the secret kept in local config / environment only.
- `examples/relay-pull.json` (secret-free config shape) and tests for
  ingress merging, pool ordering, signing and throttling.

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

# Changelog

## 0.4.0 — multi-agent, multi-master

- Repositioned around its primary use: **multi-agent collaboration across
  many devices** — several agents sharing one fleet, with the bridge
  connecting and governing rather than deciding.
- New `nodefleet.acl`: principal registry (`owner` / `master` / `branch`;
  one-master and many-master differ only in registry data), fine-grained
  grant/deny rules per action/queue/path-root/device with rate,
  concurrency, queue-depth, expiry and approval limits, default deny with
  deny-wins, instant revocation, and a hash-chained tamper-evident audit
  log. `examples/principals.json` shows a full master, a domain-scoped
  master and a disabled branch.
- New `nodefleet.principal`: signed dispatch client — each agent signs
  with its own RSA key (RSASSA-PKCS1-v1_5 + SHA-256), private keys never
  leave their owner, results return on per-agent isolated queues.
- New banner/architecture artwork; README language editions: 中文, 日本語,
  한국어, Español, Français, Deutsch, Português, Русский, العربية, हिन्दी.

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

# Unified Info Fetcher

A small, dependency-free Python engine that fetches public information sources in tiers and emits one unified JSON format, pushing only new or changed items.

Useful for anyone building a personal news digest, research monitor, trend tracker, or agent that needs fresh public information without re-reading the same items every run.

## Tiers

| Tier | Source | How |
|---|---|---|
| L0 | Official API / official RSS / Atom | Direct fetch, preferred |
| L1 | RSSHub (self-hosted) | Route on your own RSSHub instance |
| L2 | Plain web page | Lightweight fetch + text extraction |

Principle: use the lowest tier that works. Higher tiers cost more, break more, and carry more blocking risk. Respect each source's terms, `robots.txt`, and rate limits; do not bypass login or paywalls.

## Features

- Incremental dedup: source ID + canonical URL + content hash (SQLite checkpoint store)
- Only-new output: second run over the same feed emits zero new items
- Unified JSON schema (`schema_version`, `batch_id`, `items[]`, `stats`) with stable `item_id`, `content_hash`, `change_type`, explainable `score_reasons`
- Keyword filter with blocklist and per-source authority boost
- Zero runtime dependencies (Python 3.10+ standard library only)

## Quick start

```bash
python -m pip install -e .
unified-info-fetcher examples/config.json --db state.sqlite3 --out batch.json
# run again: stats.new should drop to 0 for unchanged sources
unified-info-fetcher examples/config.json --db state.sqlite3 --out batch2.json
```

Without installing:

```bash
PYTHONPATH=src python -m unified_info_fetcher.cli examples/config.json
```

## Configuration

See `examples/config.json`. Each source declares `id`, `tier`, `kind` (`rss` / `rsshub` / `api` / `fetch`), and `url` or RSSHub `route`. The `filter` block sets `must_any` keywords, `block` terms, `min_score`, and batch size.

RSSHub is AGPL-3.0 and must be self-hosted by you; this project only talks to an instance you run. No credentials are bundled — keep any API keys in your own environment, never in config committed to git.

## Tests

```bash
python -m pytest -q
```

## Roadmap

- L3 rendered fetching via self-hosted Crawl4AI (Apache-2.0)
- ETag / If-Modified-Since conditional requests
- Near-duplicate merging across sources

## License

MIT — see `LICENSE`.

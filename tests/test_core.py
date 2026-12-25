import sys; sys.path.insert(0,"src")
from unified_info_fetcher.core import run, canonical
RSS=b"""<rss><channel><item><title>AI release</title><link>https://example.com/a?utm_source=x</link><description>New AI model</description><guid>1</guid></item></channel></rss>"""
def fake(url): return RSS
def test_incremental_dedup(tmp_path):
    cfg={"consumer":"demo","sources":[{"id":"demo","name":"Demo","tier":"L0","kind":"rss","url":"https://example.com/feed"}],
         "filter":{"must_any":["AI"],"min_score":0.1}}
    db=str(tmp_path/"s.db"); first=run(cfg,db,fake); second=run(cfg,db,fake)
    assert first["stats"]["new"]==1 and second["stats"]["new"]==0 and second["stats"]["deduped"]==1
    assert first["items"][0]["canonical_url"]=="https://example.com/a"
def test_canonical(): assert canonical("https://EXAMPLE.com/a/?utm_x=1&b=2")=="https://example.com/a?b=2"

from __future__ import annotations
import hashlib, html, json, re, sqlite3, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

def now_iso(): return datetime.now(timezone.utc).isoformat()
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def norm(s): return re.sub(r"\s+", " ", html.unescape(s or "")).strip()
def canonical(url):
    p = urllib.parse.urlsplit(url)
    q = [(k,v) for k,v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_")]
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), p.path.rstrip("/") or "/", urllib.parse.urlencode(q), ""))

@dataclass
class Item:
    source_id: str; source_name: str; tier: str; url: str; title: str
    summary: str = ""; content: str = ""; external_id: str = ""; published_at: str | None = None
    def to_dict(self, change="new", score=0.0, reasons=None):
        cu = canonical(self.url)
        return {"item_id":"sha256:"+sha(self.source_id+(self.external_id or cu)),
          "source_id":self.source_id,"source_name":self.source_name,"tier":self.tier,
          "url":self.url,"canonical_url":cu,"title":norm(self.title),"summary":norm(self.summary),
          "content_md":norm(self.content),"content_level":"full" if self.content else ("summary" if self.summary else "title_only"),
          "author":None,"published_at":self.published_at,"fetched_at":now_iso(),"language":None,"tags":[],
          "metrics":{"views":None,"likes":None,"comments":None},
          "content_hash":"sha256:"+sha(norm(self.title)+norm(self.content or self.summary)),
          "change_type":change,"score":round(score,3),"score_reasons":reasons or []}

def fetch_bytes(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent":"unified-info-fetcher/0.1 (+https://github.com/syemzknd)"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

def parse_feed(data, source):
    root = ET.fromstring(data); items=[]
    # RSS
    for e in root.iter("item"):
        g=lambda t: norm(e.findtext(t) or "")
        items.append(Item(source["id"],source.get("name",source["id"]),source.get("tier","L0"),g("link"),g("title"),g("description"),"",g("guid"),g("pubDate") or None))
    # Atom (namespace-agnostic)
    for e in root.iter():
        if e.tag.endswith("}entry") or e.tag=="entry":
            vals={}; link=""
            for c in e:
                tag=c.tag.split("}")[-1]
                if tag=="link": link=c.attrib.get("href","")
                else: vals[tag]=norm(c.text or "")
            items.append(Item(source["id"],source.get("name",source["id"]),source.get("tier","L0"),link,vals.get("title",""),vals.get("summary",""),vals.get("content",""),vals.get("id",""),vals.get("published") or vals.get("updated")))
    return [i for i in items if i.url and i.title]

class TextExtractor(HTMLParser):
    def __init__(self): super().__init__(); self.title=""; self.parts=[]; self._t=False; self._skip=0
    def handle_starttag(self,t,a):
        if t=="title": self._t=True
        if t in ("script","style","nav","footer"): self._skip+=1
    def handle_endtag(self,t):
        if t=="title": self._t=False
        if t in ("script","style","nav","footer") and self._skip: self._skip-=1
    def handle_data(self,d):
        if self._t: self.title+=d
        elif not self._skip and d.strip(): self.parts.append(d.strip())

def parse_html(data, source, url):
    p=TextExtractor(); p.feed(data.decode("utf-8","ignore"))
    return [Item(source["id"],source.get("name",source["id"]),"L2",url,p.title or url," ".join(p.parts)[:500]," ".join(p.parts))]

def parse_json_api(data, source):
    obj=json.loads(data); rows=obj if isinstance(obj,list) else obj.get("items",obj.get("data",[]))
    out=[]
    for r in rows:
        if isinstance(r,dict) and r.get("url") and r.get("title"):
            out.append(Item(source["id"],source.get("name",source["id"]),"L0",r["url"],r["title"],r.get("summary",""),r.get("content",""),str(r.get("id","")),r.get("published_at")))
    return out

def load_source(source, rsshub_base="http://127.0.0.1:1200", fetcher=fetch_bytes):
    kind=source.get("kind","rss"); tier=source.get("tier","L0")
    if kind=="rsshub":
        url=rsshub_base.rstrip("/")+source["route"]; return parse_feed(fetcher(url),{**source,"tier":"L1"})
    if kind=="api": return parse_json_api(fetcher(source["url"]),source)
    if kind=="fetch": return parse_html(fetcher(source["url"]),source,source["url"])
    return parse_feed(fetcher(source["url"]),source)  # rss/atom L0

class Store:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript("""CREATE TABLE IF NOT EXISTS items(item_id TEXT PRIMARY KEY,content_hash TEXT,first_seen TEXT);
        CREATE TABLE IF NOT EXISTS checkpoints(source_id TEXT PRIMARY KEY,last_success_at TEXT,fail_streak INTEGER DEFAULT 0);""")
    def classify(self,d):
        row=self.db.execute("SELECT content_hash FROM items WHERE item_id=?",(d["item_id"],)).fetchone()
        if row is None: return "new"
        return "updated" if row[0]!=d["content_hash"] else None
    def save(self,d):
        self.db.execute("INSERT OR REPLACE INTO items VALUES(?,?,?)",(d["item_id"],d["content_hash"],now_iso())); self.db.commit()
    def checkpoint(self,sid,ok):
        if ok: self.db.execute("INSERT OR REPLACE INTO checkpoints VALUES(?,?,0)",(sid,now_iso()))
        else: self.db.execute("INSERT INTO checkpoints VALUES(?,NULL,1) ON CONFLICT(source_id) DO UPDATE SET fail_streak=fail_streak+1",(sid,))
        self.db.commit()

def score_item(d, filt):
    text=(d["title"]+" "+d["summary"]+" "+d["content_md"]).lower(); reasons=[]; score=0.0
    for k in filt.get("must_any",[]):
        if k.lower() in text: score+=0.3; reasons.append(f"keyword:{k}")
    for k in filt.get("block",[]):
        if k.lower() in text: return -1,[f"blocked:{k}"]
    boost=filt.get("authority_boost",{}).get(d["source_id"],0)
    if boost: score+=boost; reasons.append(f"authority+{boost}")
    return min(score,1.0),reasons

def run(config, db_path="state.sqlite3", fetcher=fetch_bytes):
    store=Store(db_path); out=[]; stats={"fetched":0,"new":0,"updated":0,"deduped":0,"failed_sources":[]}
    seen_hashes=set()
    for source in config.get("sources",[]):
        try: items=load_source(source,config.get("rsshub_base","http://127.0.0.1:1200"),fetcher); store.checkpoint(source["id"],True)
        except Exception as e: stats["failed_sources"].append({"source_id":source.get("id"),"error":str(e)[:200]}); store.checkpoint(source.get("id","?"),False); continue
        stats["fetched"]+=len(items)
        for it in items:
            d=it.to_dict(); change=store.classify(d)
            if change is None or d["content_hash"] in seen_hashes: stats["deduped"]+=1; continue
            seen_hashes.add(d["content_hash"])
            s,reasons=score_item(d,config.get("filter",{}))
            if s < config.get("filter",{}).get("min_score",0): stats["deduped"]+=1; continue
            d["change_type"]=change; d["score"]=round(s,3); d["score_reasons"]=reasons
            store.save(d); out.append(d); stats[change]+=1
    out=out[:config.get("filter",{}).get("max_items_per_batch",100)]
    return {"schema_version":"1.0","batch_id":datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S"),"generated_at":now_iso(),
            "consumer":config.get("consumer","default"),"items":out,"stats":stats}

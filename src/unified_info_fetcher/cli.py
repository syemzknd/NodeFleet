import argparse, json
from .core import run
def main():
    p=argparse.ArgumentParser(prog="unified-info-fetcher",description="Fetch L0/L1/L2 sources, dedup incrementally, emit unified JSON.")
    p.add_argument("config"); p.add_argument("--db",default="state.sqlite3"); p.add_argument("--out",default="-")
    a=p.parse_args(); cfg=json.load(open(a.config,encoding="utf-8")); result=run(cfg,a.db)
    text=json.dumps(result,ensure_ascii=False,indent=2)
    if a.out=="-": print(text)
    else: open(a.out,"w",encoding="utf-8").write(text)
if __name__=="__main__": main()

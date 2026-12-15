import sys,json
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0,str(Path(__file__).parent)); from urai import urai,T,DIR
def k(f):
    try: return Path(f).name,urai(f)
    except Exception as e: return Path(f).name,repr(e)
if __name__=='__main__':
    with Pool(4) as p: h=dict(p.imap_unordered(k,[str(x) for x in sorted(DIR.glob('*.pdf'))]))
    (DIR/'mentah.json').write_text(json.dumps(h,ensure_ascii=False),encoding='utf-8')
    for f in sorted(h):
        if isinstance(h[f],str): print(f,h[f]); continue
        print(f[:13],*[f"{v}:{sorted({x[1] for x in h[f] if x[0]==v})}b{sum(1 for x in h[f] if x[0]==v and x[3])}k{sorted({len(x[3]) for x in h[f] if x[0]==v and x[3]})}" for v in T])

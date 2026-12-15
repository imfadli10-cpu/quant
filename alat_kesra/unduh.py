import sys, re, time, json, requests
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); from pub import api, daftar
OUT=Path('D:/quant/data/kesra2024'); OUT.mkdir(parents=True,exist_ok=True)
DOM='1100 1200 1300 1400 1500 1600 1700 1800 1900 2100 3100 3200 3300 3400 3500 3600 5100 5200 5300 6100 6200 6300 6400 6500 7100 7200 7300 7400 7500 7600 8100 8200 9100 9400'.split()
idx={}
for d in DOM:
    for kw in ('statistik kesejahteraan rakyat','kesejahteraan rakyat'):
        x=[r for y in (2024,2025) for r in daftar('publication',d,keyword=kw,year=y)]
        x=[r for r in x if re.search(r'statistik kesejahteraan rakyat',r['title'],re.I) and '2024' in r['title'] and not re.search('infografis|indikator',r['title'],re.I)]
        if x: break
    if not x: print(d,'TIDAK ADA',flush=True)
    for r in {r['pub_id']:r for r in x}.values():
        f=OUT/f"{d}_{r['pub_id'][:8]}.pdf"; idx[f.name]={'judul':r['title'],'domain':d,'pub_id':r['pub_id'],'rilis':r.get('rl_date')}
        if not f.exists():
            u=r.get('pdf') or (api('view',model='publication',domain=d,lang='ind',id=r['pub_id']).get('data') or {}).get('pdf')
            for i in range(3):
                try:
                    b=requests.get(u,headers={'User-Agent':'Mozilla/5.0 (riset data BPS)'},timeout=300).content
                    assert b[:4]==b'%PDF',b[:40]; f.write_bytes(b); break
                except Exception as e: print('  ulang',type(e).__name__,str(e)[:60] if isinstance(e,AssertionError) else '',flush=True); time.sleep(5)
            time.sleep(2)
        print(d,r['title'],r.get('size'),'OK' if f.exists() else 'GAGAL',flush=True)
    (OUT/'indeks.json').write_text(json.dumps(idx,indent=1,ensure_ascii=False),encoding='utf-8')

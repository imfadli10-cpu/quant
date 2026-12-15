import requests, time, json
from pathlib import Path
K=Path('D:/quant/kunci_bps.txt').read_text().strip()
def api(path,**q):
    for i in range(4):
        try:
            r=requests.get('https://webapi.bps.go.id/v1/api/'+path,params={**q,'key':K},headers={'User-Agent':'Mozilla/5.0 (riset data BPS)'},timeout=60)
            return r.json()
        except Exception as e: err=type(e).__name__; time.sleep(3)
    return {'gagal':err}
def daftar(model,dom,**q):
    j=api('list',model=model,domain=dom,lang='ind',**q); d=j.get('data')
    return d[1] if isinstance(d,list) and len(d)>1 else []
if __name__=='__main__':
    for kw in ['kesejahteraan rakyat','statistik kesehatan','kemiskinan kabupaten/kota','kabupaten/kota']:
        for y in (2024,2025):
            for x in daftar('publication','0000',keyword=kw,year=y): print(kw,y,x['pub_id'],x['title'],x.get('size'))
            time.sleep(1)
    for dom in ('5300','3200','9400'):
        for y in (2024,2025):
            for x in daftar('publication',dom,keyword='kesejahteraan rakyat',year=y): print(dom,y,x['pub_id'],x['title'],x.get('rl_date'),x.get('size'))
            time.sleep(1)

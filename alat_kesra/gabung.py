import sys,json,re,difflib
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).parent)); from pub import api
DIR=Path('D:/quant/data/kesra2024'); h=json.loads((DIR/'mentah.json').read_text(encoding='utf-8')); idx=json.loads((DIR/'indeks.json').read_text(encoding='utf-8'))
F=DIR/'api.json'
if not F.exists(): F.write_text(json.dumps({v:api('list',model='data',domain='0000',var=v,th=124) for v in (2644,2830,2748)}))
A=json.loads(F.read_text()); kan={str(x['val']):x['label'].strip() for x in A['2644']['vervar']}
def dari_api(v): return {k[:4]:x for k,x in A[str(v)]['datacontent'].items()}
ALIAS={'tobasamosir':'toba','mahakamhulu':'mahakamulu','siautagulandangbiaro':'kepulauansiautagulandangbiaro','pasangkayu':'mamujuutara','kepulauantanimbar':'malukutenggarabarat','pangkep':'pangkajenedankepulauan','bau bau':'baubau','pangkajenekepulauan':'pangkajenedankepulauan'}
def nrm(s):
    s=s.lower(); s=re.sub(r'\bkab(upaten)?\b\.?|\bkota administrasi\b|\bkota adm\b\.?|\badm(inistrasi)?\b\.?|\bregency\b|\bmunicipality\b|\bcity\b','',s); s=re.sub(r'\bkep\b\.?','kepulauan',s)
    s=re.sub('[^a-z]','',s); return {v:k for k,v in ALIAS.items()}.get(s,s) if s in ('toba',) else ALIAS.get(s,s)
N72='Banggai Kepulauan|Banggai|Morowali|Poso|Donggala|Tolitoli|Buol|Parigi Moutong|Tojo Una-una|Sigi|Banggai Laut|Morowali Utara|Palu'.split('|')
M1='11.21 16.39 13.77 22.48 24.26 23.36 9.70 11.27 10.46 24.19 24.31 24.25 24.49 25.75 25.12 23.54 26.25 24.87 28.96 33.99 31.44 20.95 23.92 22.41 16.91 19.12 18.00 27.56 30.19 28.85 8.51 9.37 8.94 11.16 14.96 12.98 22.76 22.90 22.83'
M2='13.71 24.62 24.95 36.72 13.10 19.84 23.87 43.19 7.80 21.11 25.88 45.22 8.88 18.00 24.39 48.73 13.02 17.65 19.24 50.09 16.38 19.45 22.78 41.40 14.59 20.45 27.03 37.93 18.85 21.28 24.86 35.00 12.96 22.65 26.23 38.16 14.96 22.00 20.76 42.28 12.28 18.07 23.90 45.75 10.03 17.93 25.71 46.34 8.29 15.91 21.73 54.07'
M1=[float(x) for x in M1.split()]; M2=[float(x) for x in M2.split()]
f72=[f for f in h if f.startswith('7200')][0]
h[f72]+=[['keluhan',94,n,M1[3*i:3*i+3],None] for i,n in enumerate(N72)]+[['kawin',122,n,M2[4*i:4*i+4]+[100.0],None] for i,n in enumerate(N72)]
VAR={'kawin':'X2','keluhan':'X5','sakit':'X6','jamin':'X7','rokok':'X8','masak':'X9'}
out={}; prov=[]; log=[]
for f,R in sorted(h.items()):
    if isinstance(R,str): log.append((f,'GAGAL',R)); continue
    dom=f[:2]; K={k:v for k,v in kan.items() if k[:2] in {'91':('91','92'),'94':('94','95','96','97')}.get(dom,(dom,))}
    nk={k:nrm(re.sub(r'^Kota ','',v) if v.startswith('Kota ') and k!='6302' else v) for k,v in K.items()}
    if '6302' in nk: nk['6302']='kotabaru'
    iskota=lambda k:int(k[2:])>=71
    for v in VAR:
        sek=''; dipakai={}
        for _,hal,n,a,kk in [x for x in R if x[0]==v and (not x[3] or len(x[3])>=3) and not (v=='rokok' and len(x[3])>5)]:
            if n.startswith('#'): sek=n[1:]; continue
            b=nrm(n); kota=None
            if re.match(r'\s*(kota|municipality)\b',n,re.I) and b not in ('kotabaru','kotawaringinbarat','kotawaringintimur') : kota=True; b=b[4:] if b.startswith('kota') and b!='kotamobagu' else b
            elif re.match(r'\s*kab',n,re.I): kota=False
            elif sek: kota=sek=='kota'
            c=[k for k in nk if nk[k]==b]
            if len(c)>1: c2=[k for k in c if kota is not None and iskota(k)==kota]; c=c2 if len(c2)==1 else sorted(c)
            if not c:
                m=difflib.get_close_matches(b,set(nk.values()),1,0.86)
                if m and len(b)>4: c=[k for k in nk if nk[k]==m[0]]; log.append((f,v,f'{n} ~ {m[0]}'))
                if len(c)>1: c=[k for k in c if iskota(k)==bool(kota)]
            if not c: prov.append((f,v,hal,n,a)); continue
            c=[k for k in c if k not in dipakai] or c[:0]
            if not c: log.append((f,v,hal,'dobel',n,a)); continue
            dipakai[c[0]]=a; out.setdefault(c[0],{})[v]=(a,f,hal,kk)

    # cadangan urutan: nama rusak (huruf bertumpuk) tapi jumlah baris pas
    urut=[];
    for v in VAR:
        sisa=[k for k in K if v not in out.get(k,{})]
        rusak=[x for x in prov if x[0]==f and x[1]==v]
        rusak=[x for x in rusak if nrm(x[3]) not in ('jawatimur',)]
        if dom=='35' and sisa and len(rusak)==len(sisa):
            for k,x in zip(sisa,rusak): out.setdefault(k,{})[v]=(x[4],f,x[2],None); log.append((f,v,'urutan',k,kan[k],x[3],x[4]))
NA='NA'
def isi(k):
    o=out.get(k,{}); r={}; c={}
    if 'kawin' in o:
        a=o['kawin'][0]
        if len(a)==5: r['X2']=None if a[0]==NA else a[0]; c['X2']='NA' if a[0]==NA else ''
        else: c['X2']='definisi beda (<19)'
    for v,x in (('keluhan','X5'),('sakit','X6')):
        if v in o:
            a=o[v][0]; r[x]=None if a[2]==NA else a[2]
            if NA not in a[:3] and not min(a[:2])-.011<=a[2]<=max(a[:2])+.011: c[x]='CURIGA total di luar L/P'
    if 'jamin' in o:
        a,_,_,kk=o['jamin']; 
        if kk and kk-2!=len(a)-1: c['X7']=f'kolom {kk}/{len(a)}'
        r['X7']=None if a[-1]==NA else round(100-a[-1],2)
    if 'rokok' in o:
        a=o['rokok'][0]
        if a[-1]==100 and len(a)==5:
            if NA not in a[:2]: r['X8']=round(a[0]+a[1],2)
            elif NA not in a[2:4]: r['X8']=round(100-a[2]-a[3],2); c['X8']='sisa'
            else: r['X8']=None; c['X8']='NA '+str(a)
        else: c['X8']='format '+str(a)
    if 'masak' in o:
        a,_,_,kk=o['masak']; b=a[:-1] if a[-1]==100 and len(a)>3 else a
        if not kk: c['X9']='kolom?'+str(a)
        else:
            z=a[kk-2]
            if z!=NA: r['X9']=z
            else: r['X9']=None; c['X9']='NA'
            r['_masak']=a
    return r,c
if __name__=='__main__':
    from collections import Counter
    T=pd.DataFrame({k:isi(k)[0] for k in kan}).T; C=pd.DataFrame({k:isi(k)[1] for k in kan}).T.fillna('')
    for x in ('X2','X5','X6','X7','X8','X9'):
        print(x,T[x].notna().sum(),'| catatan',Counter(C[x]).most_common(5) if x in C else '', '| tak ada tabel',[(k,kan[k]) for k in kan if {w:q for q,w in VAR.items()}[x] not in out.get(k,{})][:40])
        print(T[x].astype(float).describe().round(2).to_dict())
    for v in ('kawin','rokok','masak'):
        b=[(kan[k],o[v][0]) for k,o in out.items() if v in o and NA not in o[v][0] and len(o[v][0])>3 and abs(sum(o[v][0][:-1])-100)>.06]; print('jumlah != 100',v,len(b),b[:12])
    print('kolom kayu',Counter((x['masak'][1][:4],x['masak'][3]) for x in out.values() if 'masak' in x))
    print('kolom jamin',Counter((x['jamin'][3],len(x['jamin'][0])) for x in out.values() if 'jamin' in x))
    print('LOG'); [print(x) for x in log]

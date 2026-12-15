"""Urai 6 tabel dari PDF Kesra provinsi -> baris mentah (dom, file, var, halaman, nama, angka[])."""
import re, sys, json
from pathlib import Path
import pdfplumber
import pypdfium2 as pdfium
DIR=Path('D:/quant/data/kesra2024')
# var: (pola judul, pola larangan)
T={'kawin':(r'perempuan pernah kawin berumur 10 tahun ke atas.{0,60}umur (saat )?perkawinan.{0,20}pertama',r'$^'),
   'keluhan':(r'penduduk yang mempunyai keluhan kesehatan (dalam|selama) sebulan terakhir.{0,40}(jenis kelamin|tipe daerah|kabupaten)',r'rawat jalan|berobat|mengobati'),
   'sakit':(r'angka kesakitan',r'$^'),
   'jamin':(r'persentase penduduk.{0,60}jenis jaminan kesehatan yang dimiliki',r'rawat'),
   'rokok':(r'penduduk berumur 5 tahun ke atas.{0,90}merokok tembakau',r'elektrik|batang|rokok yang'),
   'masak':(r'bahan bakar.{0,40}memasak',r'$^')}
D='\u002d\u2010\u2011\u2012\u2013\u2014\u2015\u2212\u2500\u0336'
ANG=rf'(?:\d{{1,3}}[,.]\d{{1,2}}|~\s?0(?:[,.]0+)?|100|0|[{D}]|NA|N/A|n\.?a\.?)'
def lurus(pg): return [{**o,'upright':True} for o in pg.chars if abs(o['matrix'][1])<1e-3 and o['matrix'][0]>0]
def lintang(pg):
    c=[o for o in pg.chars if o['text'].strip()]; return sum(1 for o in c if abs(o['matrix'][0])<1e-3 and abs(o['matrix'][1])>1e-3)>0.6*max(1,len(c))
def kata(pg):
    """kata + posisi; halaman yg dicetak melintang diputar dulu."""
    if not lintang(pg): return pdfplumber.utils.extract_words(lurus(pg),x_tolerance=1.5)
    c=[o for o in pg.chars if abs(o['matrix'][0])<1e-3]; naik=sum(1 for o in c if o['matrix'][1]>0)>len(c)/2; H,W=float(pg.height),float(pg.width); u=[]
    for o in c:
        x0,x1,t,b=o['x0'],o['x1'],o['top'],o['bottom']
        u.append({**o,'x0':H-b if naik else t,'x1':H-t if naik else b,'top':x0 if naik else W-x1,'bottom':x1 if naik else W-x0,'doctop':x0 if naik else W-x1,'upright':True})
    return pdfplumber.utils.extract_words(u,x_tolerance=1.5)
def bersih(pg):
    if not lintang(pg): return pdfplumber.utils.extract_text(lurus(pg),x_tolerance=1.5) or ''
    L=[]
    for w in sorted(kata(pg),key=lambda a:(a['top']+a['bottom'])/2):
        y=(w['top']+w['bottom'])/2
        if L and abs(L[-1][0]-y)<3: L[-1][1].append(w)
        else: L.append([y,[w]])
    return '\n'.join(' '.join(x['text'] for x in sorted(b,key=lambda a:a['x0'])) for _,b in L)
def angka(x):
    x=x.strip('* ')
    if re.match(r'^n',x,re.I): return 'NA'
    if x[0]=='~' or x[0] in D: return 0.0
    return float(x.replace(',','.'))
def baris(teks):
    o=[]
    for l in teks.split('\n'):
        l=re.sub(r'(?<![\d,.])0,(?=\s)','',l.strip()); m=re.match(rf"^((?:\d{{1,4}}[.\s]+)*)([A-Za-z][A-Za-z .'’/()\-]*?)\s+((?:{ANG}[*¹²]*\s*)+)$",l)
        if m: o.append((m[2].strip(),[angka(x) for x in re.findall(ANG+r'\**',m[3])]))
        elif re.match(r'^(kabupaten|kota)(\s*/\s*(regency|municipality|city).*)?$',l,re.I): o.append(('#'+l.lower()[:4],[]))
    return o
def kolom(pg,cari):
    """nomor kolom (1..n) yang penandanya '(n)' paling dekat dgn kata judul."""
    w=kata(pg); c=lambda a:(a['x0']+a['x1'])/2
    t={int(x['text'][1:-1]):x for x in w if re.fullmatch(r'\(\d\)',x['text'])}
    if not t: return None
    y=min(x['top'] for x in t.values()); k=[x for x in w if re.fullmatch(cari,x['text'],re.I) and y-75<x['top']<y]
    if not k: return None
    k=k[-1]; return min(t,key=lambda n:abs(c(t[n])-c(k)))
def urai(f):
    r=pdfium.PdfDocument(f); tx=[' '.join(r[i].get_textpage().get_text_range().split()) for i in range(len(r))]; hasil=[]
    with pdfplumber.open(f) as d:
        for v,(pola,larang) in T.items():
            for i,t in enumerate(tx):
                k=t
                if 'sampling error' in t.lower() or not re.search(pola,k,re.I): continue
                j=re.search(pola,k,re.I); 
                if re.search(larang,k[max(0,j.start()-30):j.end()+60],re.I): continue
                for h in range(i,min(i+3,len(tx))):
                    if h>i and not re.search(r'lanjutan|continued',tx[h],re.I): break
                    b=baris(bersih(d.pages[h]))
                    if sum(1 for x in b if x[1])>=3:
                        kk=kolom(d.pages[h],r'kayu|wood') if v=='masak' else kolom(d.pages[h],r'none|punya') if v=='jamin' else None
                        hasil+= [(v,h,n,a,kk) for n,a in b]
    u=[]
    for x in hasil:
        if x not in u or x[2].startswith('#'): u.append(x)
    return u
if __name__=='__main__':
    for f in sys.argv[1:]:
        h=urai(f); print(f)
        for v in T:
            z=[x for x in h if x[0]==v]; print(' ',v,'hal',sorted({x[1] for x in z}),'baris',sum(1 for x in z if x[3]),'n kolom',sorted({len(x[3]) for x in z if x[3]}),'|',z[0][2:] if z else '', z[-1][2:] if z else '')

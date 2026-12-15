import sys,re; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); from gabung import *
from openpyxl.styles import Font,PatternFill,Alignment
OUT=Path.home()/'Downloads'/'DATA KESEHATAN DAN PERUMAHAN KABKOTA 2024 (BPS)'; OUT.mkdir(exist_ok=True)
PN={'11':'Aceh','12':'Sumatera Utara','13':'Sumatera Barat','14':'Riau','15':'Jambi','16':'Sumatera Selatan','17':'Bengkulu','18':'Lampung','19':'Kepulauan Bangka Belitung','21':'Kepulauan Riau','31':'DKI Jakarta','32':'Jawa Barat','33':'Jawa Tengah','34':'DI Yogyakarta','35':'Jawa Timur','36':'Banten','51':'Bali','52':'Nusa Tenggara Barat','53':'Nusa Tenggara Timur','61':'Kalimantan Barat','62':'Kalimantan Tengah','63':'Kalimantan Selatan','64':'Kalimantan Timur','65':'Kalimantan Utara','71':'Sulawesi Utara','72':'Sulawesi Tengah','73':'Sulawesi Selatan','74':'Sulawesi Tenggara','75':'Gorontalo','76':'Sulawesi Barat','81':'Maluku','82':'Maluku Utara','91':'Papua Barat','92':'Papua Barat Daya','94':'Papua','95':'Papua Selatan','96':'Papua Tengah','97':'Papua Pegunungan'}
KAYU={'35':3,'74':1,'96':3}                      # indeks kolom kayu bakar (bawaan 2), dicek dari judul kolom tiap format
AIR,SAN=dari_api(2830),dari_api(2748); R=[]; hal={}
for k in kan:
    r,_=isi(k); o=out[k]; a=o['masak'][0] if 'masak' in o else None; x9=est=None; st=''
    if k=='1371': x9=0.68
    elif k=='1374': x9=0.80
    else:
        z=a[KAYU.get(k[:2],2)]
        if z!=NA: x9=z
        else:
            b=a[:-1] if k!='7172' else a+[4.62,NA]
            n=b.count(NA); sisa=round(max(0,100-sum(y for y in b if y!=NA)),2); est=sisa if n==1 else round(sisa/2,2); st=f'NA di BPS; pasti antara 0 dan {sisa}'.replace('.',',')
    x8=r.get('X8')
    if k[:2]=='15': x8=round(sum(o['rokok'][0][:2]),2)
    if k=='3502': x8=round(25.47+1.34,2)
    x5=1.31 if k=='9703' else r.get('X5')
    R.append({'Kode':k,'Provinsi':PN[k[:2]],'Kabupaten/Kota':kan[k] if kan[k].startswith('Kota ') and k!='6302' else ('Kotabaru' if k=='6302' else kan[k]),'X2':r.get('X2'),'X3':AIR.get(k),'X4':SAN.get(k),'X5':x5,'X6':r.get('X6'),'X7':r.get('X7'),'X8':x8,'X9':x9,'X9_isi':x9 if x9 is not None else est,'Catatan X9':st})
    f=[v[1] for v in o.values()][0]; hal[k[:2]]=(f,{v:x[2]+1 for v,x in o.items()})
d=pd.DataFrame(R); X=['X2','X3','X4','X5','X6','X7','X8','X9','X9_isi']; d[X]=d[X].astype(float)
assert len(d)==514 and ((d[X]>=0)&(d[X]<=100)|d[X].isna()).all().all()
print(d[X].describe().round(2).to_string()); print('lengkap X2-X9_isi:',d[[x for x in X if x!='X9']].dropna().shape[0],'| lengkap X9 resmi:',d[X].dropna().shape[0])
for x in X: print(x,'min',d.loc[d[x].nsmallest(3).index,['Kabupaten/Kota',x]].values.tolist(),'maks',d.loc[d[x].nlargest(3).index,['Kabupaten/Kota',x]].values.tolist())
print('est maks',d.loc[d.X9.isna(),'X9_isi'].max(), 'kosong:',{x:d.loc[d[x].isna(),'Kabupaten/Kota'].tolist() for x in X if d[x].isna().sum()<15})
# cek silang: baris PROVINSI di PDF vs tabel BPS pusat (keluhan var 222) & rentang kab/kota
p=pd.read_parquet('D:/quant/data/olah/panel_bps.parquet',filters=[('var_id','in',['222'])]); p=p[(p.bulan.dt.year==2024)&(p.frek=='Y')].set_index('wilayah').nilai; p.index=[nrm(i) for i in p.index]
c=[];lu=[]
for f,v,h_,n,a in prov:
    if len(a)<3: continue
    q=nrm(n)
    if v=='keluhan' and q in p.index and a[2]!=NA: c.append((n,a[2],p[q],round(a[2]-p[q],2)))
print('cek provinsi X5 vs tabel pusat:',len(c),'cocok',sum(abs(x[3])<.011 for x in c),[x for x in c if abs(x[3])>=.011])
for f,v,h_,n,a in prov:
    for pr,nama in PN.items():
        if nrm(nama)==nrm(n):
            val={'kawin':lambda:a[0],'keluhan':lambda:a[2],'sakit':lambda:a[2],'jamin':lambda:100-a[-1] if a[-1]!=NA else None,'rokok':lambda:a[0]+a[1],'masak':lambda:a[KAYU.get(pr,2)] if len(a)>3 else None}[v]
            try: z=val()
            except Exception: continue
            s=d[d.Kode.str[:2]==pr][VAR[v] if v!='masak' else 'X9_isi']
            if z not in(None,NA) and not s.min()-.02<=z<=s.max()+.02: lu.append((n,v,z,s.min(),s.max()))
print('rata provinsi di luar rentang kab/kota:',lu)
nm={'X2':'Persentase perempuan pernah kawin (umur 10+) dengan usia perkawinan pertama ≤16 tahun','X3':'Persentase rumah tangga dengan akses air minum layak','X4':'Persentase rumah tangga dengan akses sanitasi layak','X5':'Persentase penduduk yang mempunyai keluhan kesehatan (sebulan terakhir)','X6':'Angka kesakitan penduduk','X7':'Persentase penduduk yang memiliki jaminan kesehatan','X8':'Persentase penduduk usia 5 tahun ke atas yang merokok (tembakau, sebulan terakhir)','X9':'Persentase rumah tangga dengan kayu bakar sebagai bahan bakar utama memasak','X9_isi':'X9 yang sudah diisi perkiraan untuk sel NA (sel KUNING)'}
K='Publikasi "Statistik Kesejahteraan Rakyat" tiap provinsi 2024, '
sb={'X2':K+'Tabel 5.1','X3':'https://www.bps.go.id/id/statistics-table/2/MjgzMCMy/persentase-rumah-tangga-akses-air-minum-layak-kabupaten-kota.html','X4':'https://www.bps.go.id/id/statistics-table/2/Mjc0OCMy/persentase-rumah-tangga-akses-sanitasi-layak-kabupaten-kota.html','X5':K+'Tabel 4.1 (kolom Laki-laki+Perempuan)','X6':K+'Tabel 4.2 (kolom Laki-laki+Perempuan)','X7':K+'Tabel 4.7: 100 − kolom "Tidak Punya"','X8':K+'Tabel 4.12: "Ya, setiap hari" + "Ya, tidak setiap hari"','X9':K+'Tabel 6.16 (kolom Kayu Bakar)','X9_isi':'Perkiraan: titik tengah antara 0 dan sisa persen yang belum terinci (kalau hanya kayu bakar yang NA = sisanya)'}
var=pd.DataFrame([{'Variabel':x,'Arti':nm[x],'Satuan':'Persen','Jumlah kab/kota terisi':int(d[x].notna().sum()),'Sumber (Susenas Maret 2024)':sb[x]} for x in X])
dm={x['domain_id']:x['domain_url'] for x in api('domain',type='prov')['data'][1]}
pb=pd.DataFrame([{'Provinsi':PN[q],'Judul publikasi':idx[f]['judul'],'Tanggal rilis':idx[f]['rilis'],'Link':f"{dm[idx[f]['domain']]}/id/publication/{idx[f]['rilis'].replace('-','/')}/{idx[f]['pub_id']}/{re.sub('[^a-z0-9]+','-',idx[f]['judul'].lower())}.html",**{f'Hal. PDF {VAR[v]}':m.get(v) for v in VAR}} for q,(f,m) in hal.items()])
cat=pd.DataFrame({'Catatan':['Semua angka dari BPS, Susenas Maret 2024. 514 kabupaten/kota (38 provinsi).','Sel kosong = tidak ada angkanya di BPS (bukan nol). Tanda "-" di BPS = 0.',
 'X2 kosong untuk 5 kab/kota DI Yogyakarta: publikasi DIY memakai kelompok umur <19 dan 19+, bukan ≤16. Tiga daerah lain kosong karena BPS menulis NA.',
 'X7 kosong untuk 7 daerah: angka "Tidak Punya" ditulis NA oleh BPS. X7 mencakup semua jaminan kesehatan (BPJS, Jamkesda, asuransi swasta, perusahaan).',
 'X9: BPS menulis NA bila sampling error relatif > 50% (angkanya sangat kecil). Kolom X9 = angka resmi saja; kolom X9_isi = NA diganti perkiraan (KUNING). Sebut ini di laporan kalau memakai X9_isi.',
 'Kolom "Hal. PDF" di lembar sumber_publikasi = urutan halaman file PDF, bukan nomor halaman cetak.']})
NAMA={'X9_isi':'Kayu_Bakar_Isi','X2':'Kawin_Usia_16','X3':'Air_Minum_Layak','X4':'Sanitasi_Layak','X5':'Keluhan_Kesehatan','X6':'Angka_Kesakitan','X7':'Jaminan_Kesehatan','X8':'Merokok','X9':'Kayu_Bakar'}
def ganti(t):
    if isinstance(t,str):
        for a,b in NAMA.items(): t=re.sub(rf'\b{a}\b',b,t)
    return t
kuning=d.X9.isna().values
d,var,pb,cat=[t.rename(columns=ganti).apply(lambda q:q.map(ganti) if q.dtype.kind not in 'fi' else q) for t in (d,var,pb,cat)]
w=pd.ExcelWriter(OUT/'data_kabkota_2024.xlsx',engine='openpyxl')
with w:
    for n,t in (('data',d),('variabel',var),('sumber_publikasi',pb),('catatan',cat)): t.to_excel(w,sheet_name=n,index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes='D2' if ws.title=='data' else 'A2'
        for q in ws[1]: q.font,q.fill=Font(bold=True,color='FFFFFF'),PatternFill('solid',fgColor='257DE0')
        for q in ws.columns:
            ws.column_dimensions[q[0].column_letter].width=min(90,max(len(str(z.value or '')) for z in q)+2)
            for z in q[1:]: z.alignment=Alignment(wrap_text=True,vertical='top')
    ws=w.book['data']; j=list(d.columns).index('Kayu_Bakar_Isi')+1
    for i in range(len(d)):
        if kuning[i]: ws.cell(i+2,j).fill=PatternFill('solid',fgColor='FFF200')
d.drop(columns='Catatan Kayu_Bakar').to_csv(OUT/'data_kabkota_2024.csv',index=False)
print(pb[['Provinsi','Link']].iloc[[0,18,36]].values.tolist()); print(var.iloc[:,[0,3]].to_string())

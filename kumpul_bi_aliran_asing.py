"""
ALIRAN MODAL ASING MINGGUAN (nonresiden: SAHAM, SBN, SRBI) + CDS 5 thn + kurs/yield (+ perkiraan inflasi mingguan 2020) dari siaran pers Bank Indonesia
"Perkembangan Indikator Stabilitas Nilai Rupiah" (terbit tiap Jumat MULAI Maret 2020 (COVID) s/d 27 Feb 2026; DIHENTIKAN mulai Maret 2026 — BI merujuk
ke BEI (saham) & DJPPR (SBN)). = satu-satunya sumber GRATIS arus asing pasar SAHAM Indonesia yang bisa kita ambil (situs IDX memblokir program).
Halaman publik bi.go.id (robots Allow /): daftar siaran pers + FILTER RESMI (kata kunci + rentang tanggal dd/mm/yyyy, tombol Cari), per bulan.
Isi (contoh 28 Jun 2024): 'Berdasarkan data transaksi 24 – 27 Jun 2024, nonresiden tercatat beli neto Rp19,69 triliun terdiri dari beli neto
  Rp8,30 triliun di pasar SBN, serta beli neto Rp2,23 triliun di pasar saham dan Rp9,16 triliun di SRBI. Selama tahun 2024 ... (YTD)'.
SIMPAN raw/histori/bi_aliran_asing/teks.parquet (judul, url, tanggal_rilis, teks badan ASLI -> bisa diurai ulang)
       raw/histori/bi_aliran_asing/angka.parquet (format panjang: tanggal_rilis, kunci, nilai, potongan) kunci:
         mingguan_total / mingguan_saham / mingguan_sbn / mingguan_srbi (Rp T; beli = +, jual = −; 'Rp' kadang hilang di sumber), ytd_* (sejak awal tahun, data setelmen),
         cds5y_bps, rupiah_tutup, rupiah_buka, yield_sbn10_tutup, dxy, yield_ust10.
JEBAKAN: kalimat SRBI kadang tanpa kata 'beli/jual' sendiri ('serta beli neto Rp2,23 T di pasar saham dan Rp9,16 T di SRBI' -> arah SRBI = arah
  frasa sebelumnya); angka format Indonesia (koma desimal); data mingguan = 'data transaksi' tgl Senin–Kamis, YTD = 'data setelmen'.
Cara pakai: python kumpul_bi_aliran_asing.py --histori | --urai-ulang (dari teks tersimpan) [--tes = Jun 2024 & Mar 2020, tanpa simpan]
"""
import html as htmllib
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

DASAR = "https://www.bi.go.id"
DAFTAR = DASAR + "/id/publikasi/ruang-media/news-release/Default.aspx"
H = {"User-Agent": "quant-data-collector/1.0 (personal research project)"}
P = "ctl00$ctl51$g_14ac2065_2359_4206_87d0_885173e974b1$ctl00$"
NEXT = P + "DataPagerSiaranPersList$ctl02$ctl00"
TES = "--tes" in sys.argv
BULAN = {b: i + 1 for i, b in enumerate(["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september",
                                          "oktober", "november", "desember"])}


def minta(sesi, metode, url, **k):
    for coba in range(4):
        try:
            r = sesi.request(metode, url, headers=H, timeout=(20, 120), **k)
            if r.status_code == 200:
                return r
            print(f"   ⚠️ HTTP {r.status_code}")
        except requests.RequestException as e:
            print(f"   🔌 {type(e).__name__}")
        time.sleep(10 * (coba + 1))
    return None


def hidden(h):
    return {i["name"]: i.get("value", "") for i in BeautifulSoup(h, "lxml").find_all("input", {"type": "hidden"}) if i.get("name")}


def daftar_bulan(th, bl):
    akhir = (pd.Timestamp(th, bl, 1) + pd.offsets.MonthEnd(0)).day
    isi = {P + "TextBoxSearch": "Indikator Stabilitas Nilai Rupiah", P + "textboxDatePickerAwal": f"01/{bl:02d}/{th}",
           P + "textboxDatePickerAkhir": f"{akhir:02d}/{bl:02d}/{th}"}
    sesi = requests.Session()
    r = minta(sesi, "GET", DAFTAR)
    if r is None:
        return None
    d = hidden(r.text)
    d.update({"__EVENTTARGET": "", "__EVENTARGUMENT": "", **isi, P + "ButtonFilter": "Cari"})
    r = minta(sesi, "POST", DAFTAR, data=d)
    hasil = {}
    for _ in range(10):
        if r is None:
            return None
        for u, j in re.findall(r'href="(/id/publikasi/ruang-media/news-release/Pages/[^"]+)"[^>]*>\s*([^<]{5,200})', r.text):
            j = re.sub(r"\s+", " ", htmllib.unescape(j)).replace("​", "").strip()
            if "Indikator Stabilitas" in j:
                hasil.setdefault(u, j)
        tombol = re.search(r'name="' + re.escape(NEXT) + r'"[^>]*>', r.text)
        if tombol is None or "disabled" in tombol.group(0):
            break
        d = hidden(r.text)
        d.update({"__EVENTTARGET": "", "__EVENTARGUMENT": "", **isi, NEXT + ".x": "8", NEXT + ".y": "8"})
        time.sleep(1.5)
        r = minta(sesi, "POST", DAFTAR, data=d)
    return hasil


def angka(s):
    return float(s.replace(".", "").replace(",", "."))


def tanggal_judul(j):
    m = re.search(r"\((\d{1,2})\s+([A-Za-z]+)\s+(\d{4})\)", j)
    return pd.Timestamp(int(m.group(3)), BULAN[m.group(2).lower()], int(m.group(1))) if m and m.group(2).lower() in BULAN else pd.NaT


PASAR = r"(Surat Berharga Negara|SBN|[Ss]aham|SRBI|Sekuritas Rupiah Bank Indonesia)(?: \((?:SBN|SRBI)\))?"
ARAH = r"(?:((?i:beli|jual|jula)) neto|net ((?i:beli|jual)))"   # 'jula' salah ketik (30 Apr 2021); 'Jual' huruf besar (25 Sep 2020)
NILAI = r"(?:Rp\.?\s?)?([\d.,]+) (triliun|miliar)"                # 'Rp' kadang hilang ('sebesar 2,97 triliun', 27 Mei 2022)


def rp(n, satuan):
    return angka(n) / (1000 if satuan == "miliar" else 1)       # 'Rp531,66 miliar' (12 Jun 2020)


def tanda(a):
    return 1 if a.lower() == "beli" else -1


def urai(teks):
    """-> list (kunci, nilai, potongan). Format: 2024 'beli neto Rp2,23 triliun di pasar saham'; 2020 'net jual ... di pasar saham sebesar Rp0,07 triliun';
    2025 daftar 'di pasar SRBI, SBN dan saham masing-masing sebesar Rp10,47 triliun, Rp7,84 triliun dan Rp5,73 triliun'."""
    out = []
    bagi = re.split(r"(?i:selama (?:tahun )?\d{4})|sepanjang tahun \d{4}|Aliran neto asing sepanjang|data setelmen s\.d\.?[^(]{0,30}\(ytd\)", teks, maxsplit=1)
    for awalan, bag in (("mingguan", bagi[0]), ("ytd", bagi[1] if len(bagi) > 1 else "")):
        m = re.search(r"nonresiden (?:di pasar keuangan (?:domestik )?)?(?:secara agregat )?(?:tercatat )?" + ARAH +
                      r"(?: sebesar)? (?:Rp\.?\s?)?([\d.,]+) (triliun|miliar)", bag)        # 'Rp' kadang hilang (7 Jun 2024: 'beli neto 2,42 triliun')
        if m:
            out.append((f"{awalan}_total", tanda((m.group(1) or m.group(2)).lower().replace("jula", "jual")) * rp(m.group(3), m.group(4)), m.group(0)))
        arah = ((m.group(1) or m.group(2)).lower().replace("jula", "jual")) if m else None
        sudah = set()
        # bentuk daftar 'masing-masing sebesar'
        for f in re.finditer(ARAH + r"? ?di pasar ([A-Za-z ,]+?) masing-masing sebesar ((?:" + NILAI + r"(?:,\s*|\s+dan\s+)?)+)", bag):
            a = (f.group(1) or f.group(2) or arah or "").lower().replace("jula", "jual")
            nama = [x.strip() for x in re.split(r",|\bdan\b", f.group(3)) if x.strip()]
            nilai = re.findall(NILAI, f.group(4))
            if a and len(nama) == len(nilai):
                for nm, (n, s) in zip(nama, nilai):
                    k = f"{awalan}_{ {'sekuritas rupiah bank indonesia': 'srbi'}.get(nm.lower(), nm.lower()) }".replace(" ", "")
                    out.append((k, tanda(a) * rp(n, s), f.group(0)[:200]))
                    sudah.add(k)
        pola = (r"(?:" + ARAH + r" )?(?:sebesar )?(?:" + NILAI + r" (?:(?:di|pada) )?(?:pasar )?" + PASAR +
                r"|(?:di|pada) (?:pasar )?" + PASAR + r" (?:" + ARAH + r" )?sebesar " + NILAI + r")")
        for f in re.finditer(pola, bag):
            g = f.groups()
            arah = (g[0] or g[1] or g[6] or g[7] or arah or "").lower().replace("jula", "jual") or None
            if arah is None:
                continue
            if g[2]:
                n, s, ps = g[2], g[3], g[4]
            else:
                n, s, ps = g[8], g[9], g[5]
            k = f"{awalan}_" + {"sekuritas rupiah bank indonesia": "srbi", "surat berharga negara": "sbn"}.get(ps.lower(), ps.lower())
            if k in sudah:
                continue                                  # ambil penyebutan PERTAMA (data transaksi), bukan setelmen
            sudah.add(k)
            out.append((k, tanda(arah) * rp(n, s), f.group(0)))
    for kunci, pola in (("cds5y_bps", r"CDS[^.]*?(?:sebesar|ke) ([\d.,]+) bps"),
                        ("rupiah_tutup", r"ditutup[^.]{0,40}?Rp\.?\s?(\d{1,2}\.\d{3})"),
                        ("rupiah_buka", r"dibuka[^.]{0,40}?Rp\.?\s?(\d{1,2}\.\d{3})"),
                        ("yield_sbn10_tutup", r"Yield SBN[^.]*?10 tahun [a-z ]*?(?:ke|di) (?:level )?([\d.,]+)%"),
                        ("dxy", r"DXY[^.]{0,40}?level ([\d.,]+?)\s?\.?(?:\s|$)"),
                        ("yield_ust10", r"UST[^.]*?10 tahun [a-z ]*?(?:ke|di) (?:level )?([\d.,]+)%"),
                        ("inflasi_sph_mtm", r"diperkirakan sebesar (-?[\d,]+)% \(mtm\)")):
        m = re.search(pola, teks)
        if m:
            out.append((kunci, angka(m.group(1).rstrip(".")), m.group(0)[:200]))
    return out


def tanggal_teks(teks):
    m = re.search(r"Pada pagi hari \w+\s?,? (\d{1,2}) ([A-Za-z]+) (\d{4})", teks)
    return pd.Timestamp(int(m.group(3)), BULAN[m.group(2).lower()], int(m.group(1))) if m and m.group(2).lower() in BULAN else pd.NaT


if "--urai-ulang" in sys.argv:                           # urai ulang dari teks ASLI tersimpan (tanpa mengunduh lagi)
    T = pd.read_parquet("data/raw/histori/bi_aliran_asing/teks.parquet")
    A = pd.DataFrame([{"tanggal_rilis": r.tanggal_rilis, "kunci": k, "nilai": v, "potongan": pot}
                      for r in T.itertuples() for k, v, pot in urai(r.teks)])
    A["tanggal_rilis"] = pd.to_datetime(A["tanggal_rilis"]).astype("datetime64[ns]")
    for k in ("kunci", "potongan"):
        A[k] = A[k].astype("string")
    w = A[A["kunci"].str.startswith("mingguan")].pivot_table(index="tanggal_rilis", columns="kunci", values="nilai", aggfunc="first")
    kom = [c for c in ("mingguan_saham", "mingguan_sbn", "mingguan_srbi") if c in w]
    selisih = (w["mingguan_total"] - w[kom].sum(axis=1, min_count=2)).abs()
    print(f"✅ {T['url'].nunique()} rilis; mingguan_saham {w['mingguan_saham'].notna().sum()}, total {w['mingguan_total'].notna().sum()}")
    print(f"   cek identitas total = saham+SBN(+SRBI): {int((selisih <= 0.05).sum())} cocok, {int((selisih > 0.05).sum())} TIDAK cocok")
    for d, v in selisih[selisih > 0.05].items():
        print(f"     ⚠️ {d:%Y-%m-%d}: selisih {v:.2f} T  " + " ".join(f"{c[9:]} {w.at[d, c]:+.2f}" for c in w.columns if pd.notna(w.at[d, c])))
    s = w["mingguan_saham"].dropna()
    print(f"   arus saham asing mingguan: median {s.median():+.2f} T, min {s.min():+.2f} ({s.idxmin():%Y-%m-%d}), maks {s.max():+.2f} ({s.idxmax():%Y-%m-%d})")
    if "--tes" not in sys.argv:
        A.to_parquet("data/raw/histori/bi_aliran_asing/angka.parquet", index=False)
        print("💾 angka.parquet ditulis ulang")
    sys.exit()
if "--histori" not in sys.argv:
    print("Seri DIHENTIKAN BI sejak Maret 2026 -> hanya mode --histori")
    sys.exit()
bulan = [(2024, 6), (2020, 3)] if TES else [(th, bl) for th in range(2018, 2027) for bl in range(1, 13) if date(th, bl, 1) <= date(2026, 3, 1)]
teks_rows, angka_rows, t0 = [], [], time.time()
sesi = requests.Session()
for th, bl in bulan:
    tautan = daftar_bulan(th, bl)
    if tautan is None:
        print(f"❌ daftar {th}-{bl:02d} gagal -> berhenti (jangan simpan histori bolong)")
        sys.exit(1)
    for u, j in tautan.items():
        time.sleep(2)
        r = minta(sesi, "GET", DASAR + u)
        if r is None:
            print(f"   ⚠️ {j}: halaman gagal")
            continue
        badan = [d.get_text(" ", strip=True) for d in BeautifulSoup(r.text, "lxml").find_all("div", class_="ms-rtestate-field")]
        badan = max(badan, key=len) if badan else ""
        badan = re.sub(r"\s+", " ", badan.replace("​", "")).strip()
        tg = tanggal_judul(j)
        if pd.isna(tg):                                   # judul tanpa tanggal -> dari 'Pada pagi hari Jumat, 20 Maret 2020'
            tg = tanggal_teks(badan)
        teks_rows.append({"tanggal_rilis": tg, "judul": j, "url": u, "teks": badan})
        for k, v, pot in urai(badan):
            angka_rows.append({"tanggal_rilis": tg, "kunci": k, "nilai": v, "potongan": pot})
    if tautan:
        print(f"   {th}-{bl:02d}: {len(tautan)} rilis ({time.time() - t0:.0f} dtk)")
    time.sleep(1.5)
T = pd.DataFrame(teks_rows).drop_duplicates("url")
A = pd.DataFrame(angka_rows)
T["tanggal_rilis"] = pd.to_datetime(T["tanggal_rilis"]).astype("datetime64[ns]")
A["tanggal_rilis"] = pd.to_datetime(A["tanggal_rilis"]).astype("datetime64[ns]")
for k in ("judul", "url", "teks"):
    T[k] = T[k].astype("string")
for k in ("kunci", "potongan"):
    A[k] = A[k].astype("string")
lengkap = A.pivot_table(index="tanggal_rilis", columns="kunci", values="nilai", aggfunc="first")
print(f"✅ {len(T)} rilis {T['tanggal_rilis'].min():%Y-%m-%d}..{T['tanggal_rilis'].max():%Y-%m-%d}; angka terurai per kunci:")
print("   " + " | ".join(f"{k} {v}" for k, v in lengkap.notna().sum().items()))
if "mingguan_saham" in lengkap:
    s = lengkap["mingguan_saham"].dropna()
    print(f"   arus saham asing mingguan: median {s.median():+.2f} T, min {s.min():+.2f} ({s.idxmin():%Y-%m-%d}), maks {s.max():+.2f} ({s.idxmax():%Y-%m-%d})")
ada_saham = lengkap.index[lengkap["mingguan_saham"].notna()] if "mingguan_saham" in lengkap else []
tanpa = T[~T["tanggal_rilis"].isin(ada_saham)]
print(f"   rilis TANPA angka saham mingguan: {len(tanpa)} (mis. {', '.join(tanpa['judul'].head(3))})")
if TES:
    print(A.head(20).to_string())
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
f = Path("data/raw/histori/bi_aliran_asing")
f.mkdir(parents=True, exist_ok=True)
T.to_parquet(f / "teks.parquet", index=False)
A.to_parquet(f / "angka.parquet", index=False)
print(f"💾 {f}/teks.parquet & angka.parquet")

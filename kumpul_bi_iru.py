"""
DATA INVESTOR RELATIONS Bank Indonesia (bi.go.id/en/iru/economic-market-data; robots Allow /) — BULANAN, tiap file memuat SELURUH HISTORI:
  SRBI      : 'Ownership of Bank Indonesia Rupiah Securities (SRBI)' = kepemilikan SRBI per jenis investor (Bank, Non Bank, + Resident,
              + NON RESIDENT, Others [SRBI dalam repo]) Rp TRILIUN + JISDOR; sejak Sep 2023 (SRBI terbit) = pengganti arus asing SRBI mingguan
              yang dihentikan BI Mar 2026.
  SVBI-SUVBI: 'Total Outstanding of SVBI and SUVBI' (sekuritas valas BI konvensional & syariah) ribu USD; sejak Nov 2023.
SIMPAN (hanya versi BARU; sidik sha256 isi; langsung ke gudang, satu commit):
  raw/bi_iru/<jenis>/arsip/<nama file asli>          zip asli
  raw/bi_iru/<jenis>/terbaru.parquet                 format panjang: tanggal, baris, nilai, satuan, file (versi TERBARU, ditimpa)
  raw/bi_iru/indeks.parquet                          jenis, bulan_halaman, file, sha256, waktu_ambil, jalur
JEBAKAN: urutan daftar halaman TIDAK teratur (SVBI: 2023..2025 lalu 2026 menurun) -> edisi terbaru dipilih dari BULAN di alamat halaman
  ('October-2026', 'March2024' tanpa tanda hubung); judul file 2026 tertulis 'As of Jan 30, 2025' (salah tulis sumber) -> tanggal dari baris header;
  tanggal kolom bukan selalu akhir bulan (2023-10-29) = apa adanya dari BI.
Cara pakai: python kumpul_bi_iru.py  |  --tes
"""
import hashlib
import html as htmllib
import io
import os
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

DASAR = "https://www.bi.go.id"
JENIS = {"SRBI": "/en/iru/economic-market-data/SRBI/Default.aspx", "SVBI-SUVBI": "/en/iru/economic-market-data/SVBI-SUVBI/Default.aspx"}
H = {"User-Agent": "quant-data-collector/1.0 (personal research project)"}
REPO = "fadli-sparks/quant-data"
TES = "--tes" in sys.argv
SEKARANG = datetime.now(timezone.utc)
BLN = {b: i + 1 for i, b in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                                        "november", "december"])}
KOLOM_INDEKS = ["jenis", "bulan_halaman", "file", "sha256", "waktu_ambil", "jalur"]


def minta(url):
    for coba in range(4):
        try:
            r = requests.get(url, headers=H, timeout=(20, 180))
            if r.status_code == 200:
                return r
            print(f"   ⚠️ HTTP {r.status_code} {url[-60:]}")
        except requests.RequestException as e:
            print(f"   🔌 {type(e).__name__}")
        time.sleep(10 * (coba + 1))
    return None


def bulan_dari(url):
    m = re.search(r"(January|February|March|April|May|June|July|August|September|October|November|December)-?(\d{4})", url, re.I)
    return pd.Timestamp(int(m.group(2)), BLN[m.group(1).lower()], 1) if m else pd.NaT


def urai(xbytes, nama):
    out = []
    for lembar, d in pd.read_excel(io.BytesIO(xbytes), sheet_name=None, header=None).items():
        kepala, satuan = None, ""
        for i in range(len(d)):
            sel = d.iloc[i]
            tgl = {j: pd.Timestamp(v) for j, v in sel.items() if isinstance(v, (pd.Timestamp, datetime))}
            if len(tgl) >= 2:
                kepala = tgl
                continue
            lab = next((str(v).strip() for v in sel.values if isinstance(v, str) and v.strip()), None)
            if kepala is None or lab is None:
                continue
            nilai = {j: pd.to_numeric(sel.get(j), errors="coerce") for j in kepala}
            if all(pd.isna(v) for v in nilai.values()):
                if re.search(r"idr|usd|trillion|billion|thousand|juta|miliar|triliun", lab, re.I):
                    satuan = lab
                continue
            for j, v in nilai.items():
                if pd.notna(v):
                    out.append({"tanggal": kepala[j], "baris": lab, "nilai": float(v), "satuan": satuan, "file": nama})
    return out


lama = pd.DataFrame(columns=KOLOM_INDEKS)
if not TES:
    from huggingface_hub import CommitOperationAdd, HfApi, hf_hub_download
    token = os.environ.get("HF_TOKEN") or Path("kunci_hf.txt").read_text().strip()
    api = HfApi(token=token)
    try:
        lama = pd.read_parquet(hf_hub_download(REPO, "raw/bi_iru/indeks.parquet", repo_type="dataset", token=token))
    except Exception as e:
        if "404" not in str(e) and "EntryNotFound" not in type(e).__name__:
            raise
sidik = set(lama["sha256"]) if len(lama) else set()
baru, ops = [], []
for jenis, hal in JENIS.items():
    r = minta(DASAR + hal)
    if r is None:
        print(f"❌ {jenis}: daftar tidak terbuka")
        continue
    link = list(dict.fromkeys(re.findall(r'href="(/en/iru/economic-market-data/' + re.escape(jenis) + r'/Pages/[^"]+)"', r.text)))
    link = sorted(((bulan_dari(u), u) for u in link if pd.notna(bulan_dari(u))), key=lambda x: x[0])
    if not link:
        print(f"❌ {jenis}: tidak ada halaman bulanan")
        continue
    bln, u = link[-1]
    time.sleep(2)
    p = minta(DASAR + u)
    z = re.findall(r'href="([^"]+\.(?:zip|xlsx))"', p.text if p else "", re.I)
    if not z:
        print(f"❌ {jenis} {bln:%Y-%m}: file tidak ditemukan")
        continue
    url = DASAR + htmllib.unescape(z[0])
    time.sleep(2)
    b = minta(url)
    if b is None:
        continue
    nama = requests.utils.unquote(url.split("/")[-1])
    isi = b.content
    xb = zipfile.ZipFile(io.BytesIO(isi)).read(zipfile.ZipFile(io.BytesIO(isi)).namelist()[0]) if nama.lower().endswith(".zip") else isi
    d = pd.DataFrame(urai(xb, nama))
    if d.empty:
        print(f"❌ {jenis}: tabel tidak terurai")
        continue
    d["tanggal"] = pd.to_datetime(d["tanggal"]).astype("datetime64[ns]")
    for k in ("baris", "satuan", "file"):
        d[k] = d[k].astype("string")
    akhir = d[d["tanggal"] == d["tanggal"].max()]
    print(f"✅ {jenis} (halaman {bln:%Y-%m}): {d['tanggal'].nunique()} tanggal {d['tanggal'].min():%Y-%m}..{d['tanggal'].max():%Y-%m-%d}; "
          f"{d['baris'].nunique()} baris; satuan '{d['satuan'].iloc[0]}'")
    print("   terakhir: " + " | ".join(f"{a} {v:,.2f}" for a, v in zip(akhir["baris"], akhir["nilai"])))
    sh = hashlib.sha256(isi).hexdigest()
    if TES or sh in sidik:
        continue
    jalur = f"raw/bi_iru/{jenis}/arsip/{nama}"
    lokal = Path("data") / jalur
    lokal.parent.mkdir(parents=True, exist_ok=True)
    lokal.write_bytes(isi)
    ft = Path(f"data/raw/bi_iru/{jenis}/terbaru.parquet")
    d.to_parquet(ft, index=False)
    ops += [CommitOperationAdd(path_in_repo=jalur, path_or_fileobj=str(lokal)),
            CommitOperationAdd(path_in_repo=f"raw/bi_iru/{jenis}/terbaru.parquet", path_or_fileobj=str(ft))]
    baru.append({"jenis": jenis, "bulan_halaman": bln, "file": nama, "sha256": sh,
                 "waktu_ambil": pd.Timestamp(SEKARANG).tz_localize(None).floor("s"), "jalur": jalur})
if TES:
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
if not baru:
    print("✅ tidak ada versi baru")
    sys.exit()
indeks = pd.concat([lama, pd.DataFrame(baru)], ignore_index=True) if len(lama) else pd.DataFrame(baru)
for k in ("bulan_halaman", "waktu_ambil"):
    indeks[k] = pd.to_datetime(indeks[k]).astype("datetime64[ns]")
for k in ("jenis", "file", "sha256", "jalur"):
    indeks[k] = indeks[k].astype("string")
Path("data/raw/bi_iru").mkdir(parents=True, exist_ok=True)
indeks.to_parquet("data/raw/bi_iru/indeks.parquet", index=False)
ops.append(CommitOperationAdd(path_in_repo="raw/bi_iru/indeks.parquet", path_or_fileobj="data/raw/bi_iru/indeks.parquet"))
for coba in range(4):
    try:
        api.create_commit(repo_id=REPO, repo_type="dataset", operations=ops, commit_message=f"BI IRU: {len(baru)} versi baru")
        break
    except Exception as e:
        if coba == 3:
            raise
        print(f"   ⚠️ upload gagal ({type(e).__name__}), coba lagi")
        time.sleep(60 * (coba + 1))
print(f"☁️  {len(baru)} versi + indeks ({len(indeks)}) di gudang")

"""
ITEMs Bank Indonesia (Indikator Terpilih Moneter dan Sistem Pembayaran) = 'Indikator Mingguan' (terbit ~tiap Jumat; No.43 = 23 Nov 2026)
Halaman publik bi.go.id/id/statistik/ekonomi-keuangan/items (robots Allow /). Tiap edisi = zip berisi SELURUH HISTORI (BI menimpa tiap edisi):
  Tabel 1 Uang Primer (mingguan/bulanan sejak 2007; kartal, giro bank di BI, SBI/surat berharga BI)
  Tabel 2 Posisi Likuiditas Bank Umum (kas, giro di BI, deposit facility, DPK...; sejak 2007)
  Tabel 3 Transaksi BI-RTGS, perputaran kliring (SKNBI) & CEK/BG KOSONG (bulanan sejak 2007) -> proksi aktivitas ekonomi & stres pembayaran
  Tabel 4 Kegiatan/Posisi Operasi Moneter MINGGUAN (SBI, Term Deposit, SRBI, RR SBN, ...; per lembar tahun sejak 2012; header 'Jan I..IV')
SIMPAN (hanya edisi BARU; sidik sha256 zip; langsung ke gudang, satu commit atomik):
  raw/items_bi/arsip/items_no<NN>-<tahun>.zip   (file asli; urai saat riset — header bertingkat per tabel, pola SEKI)
  raw/items_bi/indeks.parquet                    no, tahun, judul, tanggal_terbit (dari judul), url_zip, sha256, ukuran, waktu_ambil, jalur
Point-in-time MULAI 30 Nov 2026 (edisi lama di halaman daftar juga diarsip sekali: ~12 edisi terakhir).
JEBAKAN: nama file zip berspasi ('items no.43-2026.zip' -> %20); lembar 'Sheet1' Tabel 3 berisi QUERY SQL internal BI (bukan data).
Cara pakai: python kumpul_items_bi.py  |  --tes (daftar + 1 zip, tanpa simpan)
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
DAFTAR = DASAR + "/id/statistik/ekonomi-keuangan/items/default.aspx"
H = {"User-Agent": "quant-data-collector/1.0 (personal research project)"}
REPO = "fadli-sparks/quant-data"
TES = "--tes" in sys.argv
SEKARANG = datetime.now(timezone.utc)
BULAN = {b: i + 1 for i, b in enumerate(["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september",
                                          "oktober", "november", "desember"])}
KOLOM = ["no", "tahun", "judul", "tanggal_terbit", "url_zip", "sha256", "ukuran", "waktu_ambil", "jalur"]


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


r = minta(DAFTAR)
if r is None:
    print("❌ halaman daftar ITEMs tidak terbuka")
    sys.exit(1)
edisi = {}
for u in re.findall(r'href="(/id/statistik/ekonomi-keuangan/items/[Pp]ages/items-no\.(\d+)-(\d{4})\.aspx)"', r.text):
    edisi[(int(u[2]), int(u[1]))] = u[0]
print(f"📋 {len(edisi)} edisi di halaman daftar: " + ", ".join(f"No.{n}-{t}" for t, n in sorted(edisi)[-5:]))
if not edisi:
    print("❌ tidak ada edisi terbaca -> format halaman berubah?")
    sys.exit(1)

lama = pd.DataFrame(columns=KOLOM)
if not TES:
    from huggingface_hub import CommitOperationAdd, HfApi, hf_hub_download
    token = os.environ.get("HF_TOKEN") or Path("kunci_hf.txt").read_text().strip()
    api = HfApi(token=token)
    try:
        lama = pd.read_parquet(hf_hub_download(REPO, "raw/items_bi/indeks.parquet", repo_type="dataset", token=token))
    except Exception as e:
        if "404" not in str(e) and "EntryNotFound" not in type(e).__name__:
            raise                                    # indeks ADA tapi gagal dibaca -> berhenti
sidik_lama = set(lama["sha256"]) if len(lama) else set()
sudah = {(int(t), int(n)) for t, n in zip(lama["tahun"], lama["no"])} if len(lama) else set()

baru, ops = [], []
for (th, no), hal in sorted(edisi.items())[-1:] if TES else sorted(edisi.items()):
    if (th, no) in sudah:
        continue
    time.sleep(2)
    p = minta(DASAR + hal)
    if p is None:
        continue
    z = re.findall(r'href="([^"]+\.zip)"', p.text, re.I)
    jd = re.search(r"Indikator Mingguan No\.\s?\d+ Tanggal (\d{1,2}) ([A-Za-z]+) (\d{4})", p.text)
    tgl = pd.Timestamp(int(jd.group(3)), BULAN[jd.group(2).lower()], int(jd.group(1))) if jd and jd.group(2).lower() in BULAN else pd.NaT
    if not z:
        print(f"   ⚠️ No.{no}-{th}: zip tidak ditemukan")
        continue
    url = DASAR + htmllib.unescape(z[0]).replace(" ", "%20")
    time.sleep(2)
    b = minta(url)
    if b is None:
        continue
    isi = b.content
    try:
        nama = zipfile.ZipFile(io.BytesIO(isi)).namelist()
    except zipfile.BadZipFile:
        print(f"   ⚠️ No.{no}-{th}: zip rusak")
        continue
    sh = hashlib.sha256(isi).hexdigest()
    print(f"   ✅ No.{no}-{th} ({tgl:%Y-%m-%d}): {len(isi) / 1e6:.1f} MB, {len(nama)} tabel: {', '.join(n[:22] for n in nama)}")
    if sh in sidik_lama:
        print("      (isi sama dgn edisi tersimpan)")
    jalur = f"raw/items_bi/arsip/items_no{no:02d}-{th}.zip"
    baru.append({"no": no, "tahun": th, "judul": f"Indikator Mingguan No.{no} {th}", "tanggal_terbit": tgl, "url_zip": url, "sha256": sh,
                 "ukuran": len(isi), "waktu_ambil": pd.Timestamp(SEKARANG).tz_localize(None).floor("s"), "jalur": jalur})
    if not TES and sh not in sidik_lama:
        lokal = Path("data") / jalur
        lokal.parent.mkdir(parents=True, exist_ok=True)
        lokal.write_bytes(isi)
        ops.append(CommitOperationAdd(path_in_repo=jalur, path_or_fileobj=str(lokal)))
        sidik_lama.add(sh)
if TES:
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
if not baru:
    print("✅ tidak ada edisi baru")
    sys.exit()
indeks = pd.concat([lama, pd.DataFrame(baru)], ignore_index=True) if len(lama) else pd.DataFrame(baru)
for k in ("tanggal_terbit", "waktu_ambil"):
    indeks[k] = pd.to_datetime(indeks[k]).astype("datetime64[ns]")
for k in ("no", "tahun", "ukuran"):
    indeks[k] = indeks[k].astype("int64")
for k in ("judul", "url_zip", "sha256", "jalur"):
    indeks[k] = indeks[k].astype("string")
Path("data/raw/items_bi").mkdir(parents=True, exist_ok=True)
indeks.to_parquet("data/raw/items_bi/indeks.parquet", index=False)
ops.append(CommitOperationAdd(path_in_repo="raw/items_bi/indeks.parquet", path_or_fileobj="data/raw/items_bi/indeks.parquet"))
for coba in range(4):
    try:
        api.create_commit(repo_id=REPO, repo_type="dataset", operations=ops, commit_message=f"ITEMs BI: {len(baru)} edisi baru")
        break
    except Exception as e:
        if coba == 3:
            raise
        print(f"   ⚠️ upload gagal ({type(e).__name__}), coba lagi")
        time.sleep(60 * (coba + 1))
print(f"☁️  {len(ops) - 1} zip + indeks ({len(indeks)} edisi) di gudang")

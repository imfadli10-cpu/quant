"""
KURS PAJAK Kemenkeu (Keputusan Menteri Keuangan; fiskal.kemenkeu.go.id/informasi-publik/kurs-pajak; robots.txt 'Disallow:' kosong = semua boleh).
Kurs RESMI mingguan (berlaku Rabu–Selasa) ~25 mata uang thd rupiah, dipakai utk PPN/PPh/bea masuk impor (nilai pabean) = biaya nyata importir.
Dasar: rata-rata kurs sepekan sebelumnya (BI). Histori lewat FILTER TANGGAL RESMI halaman publik (?date=yyyy-mm-dd), sejak ~2001.
SIMPAN:
  raw/kurs_pajak/semua.parquet   format panjang: berlaku_mulai, berlaku_sampai, kode, mata_uang, nilai (Rp per 1 unit; JPY per 100 YEN (11.464 = 100 yen, 25 Nov 2026), KRW per 1; apa adanya
                                 dari sumber), perubahan, waktu_ambil (DITIMPA, baris lama DIPERTAHANKAN; gagal baca file lama -> berhenti)
  raw/harian/kurs_pajak/<tgl>    periode berlaku sekarang + 4 sebelumnya (melacak kapan KMK baru terlihat)
JEBAKAN: angka format Indonesia ('18.263,00') -> diurai sendiri sebagai teks; periode berlaku bisa > 1 pekan (libur Idul Fitri: 2 pekan;
  2001-02-07..2001-07-08 tercatat 5 bulan di sumber = apa adanya).
Cara pakai: python kumpul_kurs_pajak.py  |  --histori (laptop/server, ~1.200 permintaan, jeda 1 dtk, bisa dilanjutkan)  |  --tes
"""
import io
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL = "https://fiskal.kemenkeu.go.id/informasi-publik/kurs-pajak"
H = {"User-Agent": "quant-data-collector/1.0 (personal research project)"}
REPO = "fadli-sparks/quant-data"
TES, HISTORI = "--tes" in sys.argv, "--histori" in sys.argv
SEKARANG = datetime.now(timezone.utc)
BLN = {b: i + 1 for i, b in enumerate(["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september",
                                        "oktober", "november", "desember"])}
JALUR = "raw/kurs_pajak/semua.parquet"


def angka(s):
    s = str(s).strip().replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return float("nan")


def tgl_id(s):
    d, b, t = s.split()
    return pd.Timestamp(int(t), BLN[b.lower()], int(d))


def ambil(tanggal=None):
    """Satu halaman: (mulai, sampai, DataFrame) atau None."""
    par = {"date": tanggal.strftime("%Y-%m-%d")} if tanggal is not None else None
    for coba in range(4):
        try:
            r = requests.get(URL, params=par, headers=H, timeout=(20, 90))
            if r.status_code == 200:
                break
            print(f"   ⚠️ HTTP {r.status_code}")
        except requests.RequestException as e:
            print(f"   🔌 {type(e).__name__}")
        time.sleep(10 * (coba + 1))
    else:
        return None
    teks = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))
    m = re.search(r"Tanggal berlaku: (\d{1,2} \w+ \d{4}) - (\d{1,2} \w+ \d{4})", teks)
    tab = re.search(r'<table[^>]*kurs-pajak-table.*?</table>', r.text, re.S)
    if not m or not tab:
        return None
    mulai, sampai = tgl_id(m.group(1)), tgl_id(m.group(2))
    t = pd.read_html(io.StringIO(tab.group(0)), thousands=None, decimal="|")[0].astype(str)
    t.columns = [str(c).strip().lower() for c in t.columns]
    kol_nama = next(c for c in t.columns if "mata" in c)
    out = pd.DataFrame({
        "mata_uang": t[kol_nama].astype(str).str.strip(),
        "kode": t[kol_nama].astype(str).str.extract(r"\(([A-Z]{3})\)")[0],
        "nilai": t["nilai"].map(angka),
        "perubahan": t["perubahan"].map(angka) if "perubahan" in t.columns else float("nan"),
    })
    out = out[out["kode"].notna()]
    out.insert(0, "berlaku_sampai", sampai)
    out.insert(0, "berlaku_mulai", mulai)
    return mulai, sampai, out


def rapikan(d):
    d = d.copy()
    for k in ("berlaku_mulai", "berlaku_sampai", "waktu_ambil"):
        d[k] = pd.to_datetime(d[k]).astype("datetime64[ns]")
    for k in ("kode", "mata_uang"):
        d[k] = d[k].astype("string")
    for k in ("nilai", "perubahan"):
        d[k] = d[k].astype("float64")
    return d.sort_values(["berlaku_mulai", "kode"]).reset_index(drop=True)


def cek(d):
    usd = d[d["kode"] == "USD"].set_index("berlaku_mulai")["nilai"]
    n = d.groupby("berlaku_mulai")["kode"].nunique()
    print(f"   {d['berlaku_mulai'].nunique()} periode {d['berlaku_mulai'].min():%Y-%m-%d}..{d['berlaku_mulai'].max():%Y-%m-%d}; "
          f"mata uang per periode {n.min()}–{n.max()}; USD terakhir {usd.iloc[-1]:,.2f}")
    lomp = usd.pct_change().abs()
    if (lomp > 0.08).any():
        print("   ⚠️ lompatan USD > 8%: " + ", ".join(f"{i:%Y-%m-%d} {v:+.1%}" for i, v in usd.pct_change()[lomp > 0.08].items()))


token = api = None
lama = None
if not TES:
    from huggingface_hub import HfApi, hf_hub_download
    token = os.environ.get("HF_TOKEN") or Path("kunci_hf.txt").read_text().strip()
    api = HfApi(token=token)
    try:
        lama = pd.read_parquet(hf_hub_download(REPO, JALUR, repo_type="dataset", token=token))
    except Exception as e:
        if "404" not in str(e) and "EntryNotFound" not in type(e).__name__:
            raise


def simpan(d, pesan):
    Path("data/raw/kurs_pajak").mkdir(parents=True, exist_ok=True)
    d.to_parquet("data/" + JALUR, index=False)
    for coba in range(4):
        try:
            api.upload_file(path_or_fileobj="data/" + JALUR, path_in_repo=JALUR, repo_id=REPO, repo_type="dataset", commit_message=pesan)
            return
        except Exception as e:
            if coba == 3:
                raise
            print(f"   ⚠️ upload gagal ({type(e).__name__}), coba lagi")
            time.sleep(60 * (coba + 1))


def gabung(lama_, baru_):
    if lama_ is None or not len(lama_):
        return rapikan(baru_)
    k = ["berlaku_mulai", "kode"]
    sudah = set(map(tuple, lama_[k].astype(str).values))
    tambah = baru_[[tuple(x) not in sudah for x in baru_[k].astype(str).values]]
    return rapikan(pd.concat([lama_, tambah], ignore_index=True))


if HISTORI:
    kumpul = []
    tgl = pd.Timestamp("2000-12-27") if lama is None else lama["berlaku_sampai"].max() + pd.Timedelta(days=1)
    akhir = pd.Timestamp(SEKARANG.date())
    n0 = time.time()
    while tgl <= akhir:
        h = ambil(tgl)
        if h is None:
            tgl += pd.Timedelta(days=7)                     # tanggal tanpa periode -> loncat sepekan
            continue
        mulai, sampai, d = h
        d["waktu_ambil"] = pd.Timestamp(SEKARANG).tz_localize(None).floor("s")
        kumpul.append(d)
        tgl = max(sampai, tgl) + pd.Timedelta(days=1)
        if len(kumpul) % 50 == 0:
            print(f"   ... {mulai:%Y-%m-%d} ({len(kumpul)} periode, {time.time() - n0:.0f} dtk)", flush=True)
            if not TES:
                lama = gabung(lama, pd.concat(kumpul, ignore_index=True))
                simpan(lama, f"kurs pajak histori s/d {mulai:%Y-%m-%d}")
                kumpul = []
        time.sleep(1)
    if kumpul:
        lama = gabung(lama, pd.concat(kumpul, ignore_index=True)) if not TES else rapikan(pd.concat(kumpul, ignore_index=True))
    if lama is not None:
        cek(lama)
        if not TES:
            simpan(lama, "kurs pajak histori")
            print("☁️  histori di gudang")
    sys.exit()

# harian: periode sekarang + 4 sebelumnya
hasil, tgl = [], pd.Timestamp(SEKARANG.date())
for i in range(5):
    h = ambil(tgl)
    if h is None:
        break
    mulai, sampai, d = h
    hasil.append(d)
    tgl = mulai - pd.Timedelta(days=1)
    time.sleep(1)
if not hasil:
    sys.exit("❌ halaman kurs pajak tidak terurai")
d = pd.concat(hasil, ignore_index=True)
d["waktu_ambil"] = pd.Timestamp(SEKARANG).tz_localize(None).floor("s")
d = rapikan(d)
cek(d)
if TES:
    print(d[d["berlaku_mulai"] == d["berlaku_mulai"].max()].to_string(index=False))
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
tgl_s = SEKARANG.strftime("%Y-%m-%d")
Path("data/raw/harian/kurs_pajak").mkdir(parents=True, exist_ok=True)
d.to_parquet(f"data/raw/harian/kurs_pajak/{tgl_s}.parquet", index=False)
semua = gabung(lama, d)
simpan(semua, f"kurs pajak {tgl_s}")
print(f"✅ semua.parquet {semua['berlaku_mulai'].nunique()} periode; file harian di data/raw/harian/kurs_pajak (diunggah upload_ke_cloud)")

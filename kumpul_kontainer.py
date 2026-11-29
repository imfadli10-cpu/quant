"""
TARIF KONTAINER MINGGUAN (Drewry; terbit tiap KAMIS): World Container Index (WCI, 8 rute timur-barat) + Intra-Asia Container Index (IACI,
termasuk SHANGHAI–JAKARTA & JAKARTA–SHANGHAI) -> raw/harian/kontainer/<tgl UTC>.parquet. HANYA KE DEPAN (arsip mingguan TIDAK ada di
sitemap; mulai 29 Nov 2026). robots.txt drewry.co.uk mengizinkan halaman ini (Crawl-delay 10 -> jeda 12 dtk), tanpa larangan bot AI.
Kegunaan: biaya logistik ekspor-impor, saham pelayaran IDX (SMDR, TMAS, HAIS, NELY...), siklus perdagangan Asia.
Isi (format panjang): indeks (WCI/IACI), tanggal_indeks (dari meta 'dd Mon yyyy'), jenis:
  'komposit' = angka indeks dari meta-description (kalimat baku 'Index (WCI) decreased 3% to $4,032 per 40ft container') -> ANDAL;
  'rute'     = tarif per rute dari kalimat teks (diurai sebisanya: nama rute 'A–B'/'A to B' dipasangkan berurutan dgn '$N' di kalimat yang sama,
               HANYA kalau jumlahnya cocok) -> cek manual saat riset;
  'kalimat'  = kalimat asli yang memuat '$' (cadangan, supaya pengurai bisa diperbaiki nanti).
Kolom: indeks, tanggal_indeks, jenis, rute, nilai_usd, perubahan_pct (komposit), teks, url, waktu_ambil.
Cara pakai: python kumpul_kontainer.py  |  --tes
"""
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

TES = "--tes" in sys.argv
H = {"User-Agent": "quant-data-collector/1.0 (personal research project)"}
SEKARANG = datetime.now(timezone.utc)
HALAMAN = {"WCI": "https://www.drewry.co.uk/supply-chain-advisors/supply-chain-expertise/world-container-index-assessed-by-drewry",
           "IACI": "https://www.drewry.co.uk/supply-chain-advisors/supply-chain-expertise/intra-asia-container-index"}
KOTA = r"[A-Z][A-Za-z]+(?:\s[A-Z][A-Za-z]+)*"
RUTE = re.compile(rf"({KOTA})\s*(?:–|-|\sto\s)\s*({KOTA})")
WILAYAH = {"Asia", "Europe", "Med", "North Europe", "Intra", "Transpacific", "Transatlantic", "America", "North America", "US", "Middle East"}
ANGKA = re.compile(r"\$([\d,]+)(?![\d,]*–)")


def angka(s):
    return float(s.replace(",", ""))


def minta(url):
    for coba in range(3):
        try:
            r = requests.get(url, headers=H, timeout=60)
            if r.status_code == 200:
                return r.text
            print(f"   ⚠️ HTTP {r.status_code}")
        except requests.RequestException as e:
            print(f"   🔌 {type(e).__name__}")
        time.sleep(20 * (coba + 1))
    return None


baris = []
for n, (indeks, url) in enumerate(HALAMAN.items()):
    if n:
        time.sleep(12)                                     # Crawl-delay 10
    h = minta(url)
    if h is None:
        print(f"❌ {indeks}: halaman tidak terbuka")
        continue
    s = BeautifulSoup(h, "lxml")
    meta = s.find("meta", {"name": "description"})
    meta = meta["content"] if meta else ""
    m = re.search(r"(\d{1,2} \w{3} \d{4}).*?\((\w+)\)\s+(\w+)\s+(?:by\s+)?(\d+(?:\.\d+)?)%\s+to\s+\$([\d,]+)", meta)
    if not m:
        m2 = re.search(r"(\d{1,2} \w{3} \d{4}).*?\$([\d,]+)", meta)
    tgl = pd.to_datetime((m or m2).group(1), format="%d %b %Y") if (m or m2) else pd.NaT
    if m:
        arah = -1 if m.group(3).lower() in ("decreased", "fell", "declined", "eased", "dropped", "slipped") else 1
        baris.append({"indeks": indeks, "tanggal_indeks": tgl, "jenis": "komposit", "rute": "komposit", "nilai_usd": angka(m.group(5)),
                      "perubahan_pct": arah * float(m.group(4)), "teks": meta})
    elif m2:
        baris.append({"indeks": indeks, "tanggal_indeks": tgl, "jenis": "komposit", "rute": "komposit", "nilai_usd": angka(m2.group(2)),
                      "perubahan_pct": float("nan"), "teks": meta})
    for sc in s(["script", "style"]):
        sc.decompose()
    teks = s.get_text(" ", strip=True)
    kalimat = sorted({k.strip() for k in re.findall(r"[^.]{0,220}\$[\d,]+[^.]{0,160}\.", teks)}, key=teks.find)
    for k in kalimat:
        baris.append({"indeks": indeks, "tanggal_indeks": tgl, "jenis": "kalimat", "rute": None, "nilai_usd": float("nan"),
                      "perubahan_pct": float("nan"), "teks": k})
        rute = [f"{a}–{b}" for a, b in RUTE.findall(k)                 # nama JALUR DAGANG (Asia-Europe, Intra-Asia) bukan rute pelabuhan
                if a not in WILAYAH and b not in WILAYAH and "Index" not in a + b and "Drewry" not in a]
        nilai = [angka(x) for x in ANGKA.findall(k)]
        if rute and len(rute) == len(nilai) and "PSS" not in k and "FAK" not in k:
            for r, v in zip(rute, nilai):
                baris.append({"indeks": indeks, "tanggal_indeks": tgl, "jenis": "rute", "rute": r, "nilai_usd": v,
                              "perubahan_pct": float("nan"), "teks": k})
d = pd.DataFrame(baris)
if d.empty or (d["jenis"] == "komposit").sum() < 2:
    print("❌ angka komposit WCI/IACI tidak terbaca -> curigai format halaman berubah")
    if not TES:
        sys.exit(1)
d["tanggal_indeks"] = pd.to_datetime(d["tanggal_indeks"]).astype("datetime64[ns]")
d["url"] = d["indeks"].map(HALAMAN)
d["waktu_ambil"] = pd.Timestamp(SEKARANG).tz_localize(None).floor("s")
for k in ("indeks", "jenis", "rute", "teks", "url"):
    d[k] = d[k].astype("string")
for _, r in d[d["jenis"] == "komposit"].iterrows():
    print(f"✅ {r['indeks']} {r['tanggal_indeks']:%Y-%m-%d}: ${r['nilai_usd']:,.0f} ({r['perubahan_pct']:+.0f}%)")
rt = d[d["jenis"] == "rute"]
print(f"   {len(rt)} tarif rute terurai: " + " | ".join(f"{a} ${v:,.0f}" for a, v in zip(rt["rute"], rt["nilai_usd"])))
if TES:
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
f = Path(f"data/raw/harian/kontainer/{SEKARANG.date().isoformat()}.parquet")
f.parent.mkdir(parents=True, exist_ok=True)
d.to_parquet(f, index=False)
print(f"💾 {f}")

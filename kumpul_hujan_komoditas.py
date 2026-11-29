"""
CUACA DI WILAYAH PRODUKSI KOMODITAS (bukan kota): sawit, batu bara, nikel, timah, tembaga-emas -> Indonesia & Malaysia
Sumber: Open-Meteo (gratis non-komersial, tanpa kunci; sudah dipakai ambil_cuaca.py). Histori = ERA5 reanalisis (archive-api) sejak 1990.
Mekanisme (alasan mengumpulkan):
  - SAWIT: kekeringan (hujan < penguapan) menurunkan produksi tandan 6-24 bulan kemudian (siklus pembungaan; literatur agronomi sawit:
    Corley & Tinker 'The Oil Palm'; kemarau El Nino 2015 -> produksi turun 2016). NERACA AIR = hujan - ET0 (evapotranspirasi FAO).
  - TAMBANG terbuka (batu bara Kalimantan/Sumsel, nikel Sulawesi/Maluku Utara, timah Bangka): hujan lebat menghentikan penambangan &
    pengapalan (La Nina 2010-11 & 2022 menekan produksi batu bara).
  - Grasberg/Batu Hijau (tembaga-emas): longsor/banjir.
Titik = koordinat KASAR sentra produksi (kabupaten), dipilih 29 Nov 2026 SEBELUM data dilihat (tabel TITIK di bawah).
SIMPAN
  harian : raw/harian/hujan_komoditas/<tgl UTC>.parquet  14 hari lalu (jenis 'amatan', model cuaca terkini) + 16 hari RAMALAN (jenis 'ramalan')
           -> foto ramalan harian = data HANYA KE DEPAN (kejutan cuaca = amatan - ramalan sebelumnya).
  --histori: raw/histori/hujan_komoditas/semua.parquet  ERA5 harian 1990-01-01 s/d ~7 hari lalu (per titik, jeda 65 dtk = pola ambil_cuaca);
           tiap titik disimpan di data/raw/histori/hujan_komoditas/titik/ (lokal) -> bisa dilanjutkan; BATAS Open-Meteo ~16 titik x 36 thn per jam.
Kolom: tanggal, titik, komoditas, wilayah, lintang, bujur, hujan_mm, suhu_rata, et0_mm, jenis, waktu_ambil.
JEBAKAN: ERA5 = model (bukan alat ukur), resolusi ~25 km; hujan tropis lokal bisa meleset -> pakai agregat banyak titik/bulan.
Cara pakai: python kumpul_hujan_komoditas.py  |  --tes  |  --histori (laptop/manual, ~35 menit)
"""
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

TES, HISTORI = "--tes" in sys.argv, "--histori" in sys.argv
SEKARANG = datetime.now(timezone.utc)
H = {"User-Agent": "quant-data-collector/1.0 (personal research project)"}
VAR = "precipitation_sum,temperature_2m_mean,et0_fao_evapotranspiration"
GANTI = {"time": "tanggal", "precipitation_sum": "hujan_mm", "temperature_2m_mean": "suhu_rata", "et0_fao_evapotranspiration": "et0_mm"}
#  titik                 komoditas   wilayah                         lintang  bujur
TITIK = [
    ("riau_rokan",        "sawit",    "Rokan Hulu, Riau",              0.90, 100.50),
    ("riau_pelalawan",    "sawit",    "Pelalawan, Riau",               0.20, 102.00),
    ("riau_indragiri",    "sawit",    "Indragiri Hulu, Riau",         -0.40, 102.50),
    ("jambi",             "sawit",    "Muaro Jambi, Jambi",           -1.70, 103.60),
    ("sumsel_oki",        "sawit",    "Ogan Komering Ilir, Sumsel",   -3.30, 104.90),
    ("sumut_labuhanbatu", "sawit",    "Labuhanbatu, Sumut",            2.20, 100.00),
    ("kalbar_sanggau",    "sawit",    "Sanggau, Kalbar",               0.10, 110.60),
    ("kalbar_ketapang",   "sawit",    "Ketapang, Kalbar",             -1.90, 110.40),
    ("kalteng_kotim",     "sawit",    "Kotawaringin Timur, Kalteng",  -2.30, 112.80),
    ("kalteng_seruyan",   "sawit",    "Seruyan, Kalteng",             -2.40, 112.30),
    ("kaltim_kutim",      "sawit",    "Kutai Timur, Kaltim",           1.00, 117.00),
    ("sabah_lahaddatu",   "sawit",    "Lahad Datu, Sabah (MY)",        5.00, 118.30),
    ("sarawak_miri",      "sawit",    "Miri, Sarawak (MY)",            4.00, 114.00),
    ("johor",             "sawit",    "Johor (MY)",                    2.00, 103.30),
    ("kaltim_kukar",      "batubara", "Kutai Kartanegara, Kaltim",    -0.40, 116.80),
    ("kaltim_berau",      "batubara", "Berau, Kaltim",                 2.00, 117.40),
    ("kaltim_sangatta",   "batubara", "Sangatta, Kaltim",              0.50, 117.50),
    ("kalsel_tabalong",   "batubara", "Tabalong, Kalsel",             -1.90, 115.50),
    ("kalsel_tanbu",      "batubara", "Tanah Bumbu, Kalsel",          -3.40, 115.90),
    ("sumsel_muaraenim",  "batubara", "Muara Enim, Sumsel",           -3.70, 103.80),
    ("sulteng_morowali",  "nikel",    "Morowali, Sulteng",            -2.80, 121.90),
    ("sultra_kolaka",     "nikel",    "Kolaka, Sultra",               -4.10, 121.60),
    ("sulsel_sorowako",   "nikel",    "Sorowako, Sulsel",             -2.50, 121.40),
    ("malut_weda",        "nikel",    "Weda, Halmahera Tengah",        0.40, 127.90),
    ("malut_obi",         "nikel",    "Pulau Obi, Malut",             -1.50, 127.60),
    ("babel_bangka",      "timah",    "Bangka, Babel",                -2.10, 106.10),
    ("babel_belitung",    "timah",    "Belitung, Babel",              -2.90, 107.80),
    ("papua_grasberg",    "tembaga",  "Mimika (Grasberg), Papua",     -4.06, 137.12),
    ("ntb_batuhijau",     "tembaga",  "Sumbawa Barat (Batu Hijau)",   -8.97, 116.78),
]
META = pd.DataFrame(TITIK, columns=["titik", "komoditas", "wilayah", "lintang", "bujur"])


def minta(url, params, coba_maks=5):
    for coba in range(coba_maks):
        try:
            r = requests.get(url, params=params, headers=H, timeout=180)
            if r.status_code == 429:
                print(f"   ⏳ batas Open-Meteo, tunggu 70 dtk ({coba + 1}/{coba_maks})")
                time.sleep(70)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print(f"   🔌 {type(e).__name__}, coba lagi 30 dtk")
            time.sleep(30)
    return None


def jadi_tabel(isi, meta):
    d = pd.DataFrame(isi["daily"]).rename(columns=GANTI)
    d["tanggal"] = pd.to_datetime(d["tanggal"]).astype("datetime64[ns]")
    for k, v in meta.items():
        d[k] = v
    return d


WAKTU = pd.Timestamp(SEKARANG).tz_localize(None).floor("s")
if HISTORI:
    akhir = (date.today() - timedelta(days=7)).isoformat()
    folder = Path("data/raw/histori/hujan_komoditas")
    folder.mkdir(parents=True, exist_ok=True)
    per_titik = folder / "titik"                     # tiap titik disimpan sendiri -> bisa dilanjutkan (batas Open-Meteo ~16 titik/jam, 29 Nov 2026)
    per_titik.mkdir(parents=True, exist_ok=True)
    bag = []
    for _, m in (META.head(2) if TES else META).iterrows():
        ft = per_titik / f"{m['titik']}.parquet"
        if ft.exists() and not TES:
            bag.append(pd.read_parquet(ft))
            print(f"   ⏭️ {m['titik']:18s} sudah ada")
            continue
        isi = minta("https://archive-api.open-meteo.com/v1/archive",
                    {"latitude": m["lintang"], "longitude": m["bujur"], "start_date": "1990-01-01", "end_date": akhir,
                     "daily": VAR, "timezone": "Asia/Jakarta"})
        if isi is None:
            print(f"🛑 {m['titik']} gagal (batas Open-Meteo per jam?) -> berhenti; titik yang sudah ada tersimpan, jalankan lagi ~1 jam lagi")
            sys.exit(1)
        d = jadi_tabel(isi, m.to_dict())
        if not TES:
            d.to_parquet(ft, index=False)
        bag.append(d)
        print(f"   ✅ {m['titik']:18s} {len(d):,} hari, hujan rata {d['hujan_mm'].mean():.1f} mm/hari, kosong {d['hujan_mm'].isna().sum()}")
        time.sleep(5 if TES else 65)
    d = pd.concat(bag, ignore_index=True).assign(jenis="era5", waktu_ambil=WAKTU)
    for k in ("titik", "komoditas", "wilayah", "jenis"):
        d[k] = d[k].astype("string")
    if TES:
        print("🧪 mode tes: tidak disimpan")
        sys.exit()
    d.to_parquet(folder / "semua.parquet", index=False)
    print(f"💾 {folder}/semua.parquet: {len(d):,} baris, {d['titik'].nunique()} titik, {d['tanggal'].min():%Y-%m-%d}..{d['tanggal'].max():%Y-%m-%d}")
    sys.exit()

# ===== harian: satu permintaan semua titik (pola kumpul_cuaca_harian.py)
isi = minta("https://api.open-meteo.com/v1/forecast",
            {"latitude": ",".join(str(x) for x in META["lintang"]), "longitude": ",".join(str(x) for x in META["bujur"]),
             "daily": VAR, "past_days": 14, "forecast_days": 16, "timezone": "Asia/Jakarta"})
if isi is None:
    print("❌ Open-Meteo gagal hari ini (besok diulang; 14 hari tumpang tindih)")
    sys.exit(1)
isi = isi if isinstance(isi, list) else [isi]
d = pd.concat([jadi_tabel(x, m.to_dict()) for x, (_, m) in zip(isi, META.iterrows())], ignore_index=True)
hari_ini_wib = pd.Timestamp(SEKARANG.astimezone(timezone(timedelta(hours=7))).date())
d["jenis"] = ["ramalan" if t >= hari_ini_wib else "amatan" for t in d["tanggal"]]
d["waktu_ambil"] = WAKTU
for k in ("titik", "komoditas", "wilayah", "jenis"):
    d[k] = d[k].astype("string")
ring = d.groupby(["komoditas", "jenis"])["hujan_mm"].mean().unstack()
print(f"✅ {d['titik'].nunique()} titik, {len(d)} baris ({d['tanggal'].min():%Y-%m-%d}..{d['tanggal'].max():%Y-%m-%d}); "
      f"kosong hujan {d['hujan_mm'].isna().sum()}")
print("   hujan rata mm/hari:\n" + ring.round(1).to_string())
if d["titik"].nunique() < len(TITIK):
    print("❌ jumlah titik kurang -> curigai jawaban API")
    sys.exit(1)
if TES:
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
f = Path(f"data/raw/harian/hujan_komoditas/{SEKARANG.date().isoformat()}.parquet")
f.parent.mkdir(parents=True, exist_ok=True)
d.to_parquet(f, index=False)
print(f"💾 {f}")

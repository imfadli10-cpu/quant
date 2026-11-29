"""
PERHATIAN EKONOMI MASYARAKAT INDONESIA dari pembaca harian Wikipedia BAHASA INDONESIA (agen 'user') — pengganti indeks FEARS
(Da-Engelberg-Gao 2015 RFS: pencarian 'resesi/inflasi/PHK' memprediksi pembalikan pasar; Google Trends tidak bisa kita ambil).
59 artikel dalam 4 kelompok: takut (cemas ekonomi, utang, pinjol, judi daring, penipuan, unjuk rasa), investasi (saham, reksa dana, emas, kripto,
IHSG, BI, OJK...), konsumen (BBM, elpiji, beras, minyak goreng, cabai, THR, UMR, PPN, BLT), bencana (Covid-19, gempa, banjir, karhutla).
JUDUL = judul KANONIK (dicek 29 Nov 2026 lewat API id.wikipedia, redirects=1): judul PENGALIHAN (mis. 'Pertalite' -> 'Produk bahan bakar minyak
Pertamina', 'Pinjol' -> 'Pinjaman daring', 'Investasi bodong' -> 'Penipuan sekuritas') TIDAK dipakai karena statistik pembacanya ~0.
'Surat Berharga Negara' & 'Trading' TIDAK ADA di id.wikipedia. JEBAKAN: artikel yang GANTI JUDUL kehilangan histori sebelum ganti judul
(lihat juga kumpul_perhatian_idx.py); judul 404 = dilaporkan & dilewati.
JEBAKAN BESAR (dicek 29 Nov 2026): PEMBACA id.wikipedia ANJLOK ~90% 2020->2026 (59 artikel: ~315 rb/bln Jul 2020 -> ~44 rb Jul 2026; ringkasan AI
  mesin pencari?) -> JANGAN pakai angka mentah; pakai porsi antar artikel / log perubahan vs median beberapa minggu. Artikel ganti judul: 'Pandemi_Covid-19'
  puncak Agu 2021 (data 2020 di judul lama 'COVID-19'); 'Pemutusan_hubungan_kerja' mulai 2018, 'Pinjaman_daring' 2021. Cek hidup: 'Resesi' 2020 1.174/hari
  (tahun lain ~80), PHK puncak Apr 2020, Bitcoin 2017 & 2021.
SIMPAN  raw/harian/wiki_ekonomi/<tgl UTC>.parquet (30 hari, tumpang tindih)  |  --histori -> raw/histori/wiki_ekonomi/semua.parquet (sejak 2015-07)
Kolom: tanggal, artikel, kelompok, pembaca.   Cara pakai: python kumpul_wiki_ekonomi.py | --tes | --histori
"""
import sys
import time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests

KELOMPOK = {
    "takut": ["Resesi", "Inflasi", "Deflasi", "Stagflasi", "Hiperinflasi", "Krisis_finansial_Asia_1997", "Krisis_keuangan_2008",
              "Krisis_finansial", "Depresi_Besar", "Pemutusan_hubungan_kerja", "Pengangguran", "Kebangkrutan", "Utang", "Utang_luar_negeri",
              "Devaluasi", "Kemiskinan", "Pinjaman_daring", "Rentenir", "Judi_daring", "Skema_Ponzi", "Penipuan_sekuritas", "Penipuan",
              "Unjuk_rasa", "Kerusuhan_Mei_1998"],
    "investasi": ["Saham", "Investasi", "Reksa_dana", "Obligasi", "Deposito", "Emas", "UBPP_Logam_Mulia", "Mata_uang_kripto", "Bitcoin",
                  "Dogecoin", "Indeks_Harga_Saham_Gabungan", "Dividen", "Penawaran_umum_perdana", "Pasar_saham", "Pasar_valuta_asing",
                  "Dolar_Amerika_Serikat", "Suku_bunga", "Bank_Indonesia", "Otoritas_Jasa_Keuangan", "Rupiah", "Bursa_Efek_Indonesia"],
    "konsumen": ["Minyak_bumi", "Produk_bahan_bakar_minyak_Pertamina", "Gas_minyak_cair", "Beras", "Minyak_masakan", "Cabai",
                 "Tunjangan_hari_raya", "Upah_minimum", "Pajak_pertambahan_nilai", "Bantuan_langsung_tunai"],
    "bencana": ["Pandemi_Covid-19", "Gempa_bumi", "Banjir", "Kebakaran_hutan_dan_lahan"],
}
H = {"User-Agent": "quant-data-collector/1.0 (personal research project; python-requests)"}
TES, HISTORI = "--tes" in sys.argv, "--histori" in sys.argv
akhir = date.today() - timedelta(days=1)
awal = date(2015, 7, 1) if HISTORI else akhir - timedelta(days=30)


def ambil(url):
    for percobaan in range(1, 6):
        try:
            r = requests.get(url, headers=H, timeout=60)
        except requests.exceptions.RequestException as e:
            print(f"   🔌 {type(e).__name__}, coba lagi")
            time.sleep(10)
            continue
        if r.status_code == 429:
            tunggu = int(r.headers.get("Retry-After", 15 * percobaan))
            print(f"   ⏳ batas Wikimedia, tunggu {tunggu} dtk")
            time.sleep(tunggu + 1)
            continue
        return r
    return None


hasil, hilang = [], []
daftar = [(k, a) for k, v in KELOMPOK.items() for a in v]
for kelompok, judul in (daftar[:4] if TES else daftar):
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/id.wikipedia/all-access/user/"
           f"{quote(judul, safe='')}/daily/{awal:%Y%m%d}/{akhir:%Y%m%d}")
    r = ambil(url)
    if r is None or r.status_code != 200:
        hilang.append(f"{judul} ({'gagal' if r is None else r.status_code})")
        continue
    for it in r.json()["items"]:
        hasil.append({"tanggal": pd.Timestamp(it["timestamp"][:8]), "artikel": judul, "kelompok": kelompok, "pembaca": it["views"]})
    time.sleep(0.5)
d = pd.DataFrame(hasil)
if d.empty:
    print("❌ tidak ada data Wikipedia")
    sys.exit(1)
d["tanggal"] = d["tanggal"].astype("datetime64[ns]")
for k in ("artikel", "kelompok"):
    d[k] = d[k].astype("string")
d["pembaca"] = d["pembaca"].astype("int64")
rata = d.groupby("artikel")["pembaca"].mean().sort_values(ascending=False)
print(f"✅ {d['artikel'].nunique()}/{len(daftar[:4] if TES else daftar)} artikel, {len(d):,} baris, {d['tanggal'].min():%Y-%m-%d}..{d['tanggal'].max():%Y-%m-%d}")
print("   terbanyak/hari: " + " | ".join(f"{a} {v:,.0f}" for a, v in rata.head(6).items()))
print("   tersedikit/hari: " + " | ".join(f"{a} {v:,.0f}" for a, v in rata.tail(4).items()))
if hilang:
    print("⚠️ tidak terambil: " + ", ".join(hilang))
if TES:
    print("🧪 mode tes: tidak disimpan")
    sys.exit()
f = Path("data/raw/histori/wiki_ekonomi/semua.parquet") if HISTORI else Path(f"data/raw/harian/wiki_ekonomi/{date.today().isoformat()}.parquet")
f.parent.mkdir(parents=True, exist_ok=True)
d.to_parquet(f, index=False)
print(f"💾 {f}")

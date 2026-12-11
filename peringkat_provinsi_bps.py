"""
PERINGKAT PROVINSI untuk SEMUA variabel BPS (domain nasional) yang punya data per provinsi, rata-rata 2020 s/d tahun berjalan (bawaan 2026; --sampai 2025).
Sumber: data/olah/panel_bps.parquet (hasil panel_bps.py dari API BPS: 1.767 variabel, label wilayah berulang sudah diperbaiki dgn kode).
Aturan:
  - seri = (var_id, kategori, frekuensi); hanya baris yang wilayahnya PROVINSI (38 nama resmi + ejaan lama: Kep./Kepulauan, DI/DIY, NAD).
  - nilai tahunan per provinsi = rata-rata semua pengamatan dalam tahun itu (bulanan/triwulanan/semester -> rata-rata tahun).
  - rata-rata = rata-rata nilai tahunan 2020-2026 (2026 = bulan/triwulan yang SUDAH terbit saja); provinsi dihitung kalau punya >= 3 tahun; seri dihitung kalau >= 25 provinsi.
  - TERTINGGI belum tentu BAIK (mis. pengangguran, kemiskinan, harga) -> lembar memuat juga TERENDAH.
Hasil: Downloads/Peringkat_Provinsi_Semua_Bidang_BPS_<tgl>.xlsx
Cara pakai: python peringkat_provinsi_bps.py
"""
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

import sys
SAMPAI = int(sys.argv[sys.argv.index("--sampai") + 1]) if "--sampai" in sys.argv else 2026
TAHUN = range(2020, SAMPAI + 1)
MIN_TAHUN, MIN_PROV = 3, 25
PROV = ["ACEH", "SUMATERA UTARA", "SUMATERA BARAT", "RIAU", "JAMBI", "SUMATERA SELATAN", "BENGKULU", "LAMPUNG", "KEP. BANGKA BELITUNG",
        "KEP. RIAU", "DKI JAKARTA", "JAWA BARAT", "JAWA TENGAH", "DI YOGYAKARTA", "JAWA TIMUR", "BANTEN", "BALI", "NUSA TENGGARA BARAT",
        "NUSA TENGGARA TIMUR", "KALIMANTAN BARAT", "KALIMANTAN TENGAH", "KALIMANTAN SELATAN", "KALIMANTAN TIMUR", "KALIMANTAN UTARA",
        "SULAWESI UTARA", "SULAWESI TENGAH", "SULAWESI SELATAN", "SULAWESI TENGGARA", "GORONTALO", "SULAWESI BARAT", "MALUKU",
        "MALUKU UTARA", "PAPUA BARAT", "PAPUA BARAT DAYA", "PAPUA", "PAPUA SELATAN", "PAPUA TENGAH", "PAPUA PEGUNUNGAN"]
BIDANG = [  # urutan penting: yang lebih khusus dulu
    ("Ketenagakerjaan", r"bekerja|angkatan kerja|pengangguran|upah|gaji|pekerja|buruh|jam kerja|tenaga kerja|TPAK|setengah pengangguran"),
    ("Pertanian & perikanan", r"padi|jagung|panen|pertanian|petani|perkebunan|ternak|sapi|ayam|telur|ikan|perikanan|tanaman|kedelai|"
                              r"pupuk|sawah|kehutanan|hutan|nilai tukar petani|NTP|NTN|NTUP|budidaya|kelapa|karet|kopi|kakao|tebu|hortikultura"),
    ("Ekonomi & keuangan", r"PDRB|produk domestik|ekspor|impor|investasi|PMA|PMDN|pendapatan|APBD|pajak|kredit|bank|industri|"
                           r"usaha|perusahaan|pertumbuhan ekonomi|neraca|nilai tambah"),
    ("Harga & inflasi", r"inflasi|harga|IHK|indeks harga|deflator"),
    ("Kemiskinan & ketimpangan", r"miskin|kemiskinan|gini|ketimpangan|garis kemiskinan|kedalaman|keparahan"),
    ("Pengeluaran & konsumsi", r"pengeluaran|konsumsi|kalori|protein"),
    ("Pendidikan", r"sekolah|pendidikan|guru|murid|siswa|mahasiswa|melek|buta huruf|APK|APM|rata-rata lama sekolah|perguruan"),
    ("Kesehatan", r"kesehatan|kematian|harapan hidup|imunisasi|gizi|stunting|rumah sakit|puskesmas|dokter|bidan|penyakit|balita|bayi|"
                  r"merokok|sanitasi|air minum|jaminan kesehatan|keluhan"),
    ("Pembangunan manusia", r"IPM|pembangunan manusia|IPG|IDG|pemberdayaan gender"),
    ("Kependudukan", r"penduduk|kelahiran|fertilitas|migrasi|rasio jenis kelamin|kepadatan|rumah tangga|perkawinan|umur"),
    ("Pariwisata & transportasi", r"wisata|hotel|tamu|kunjungan|penumpang|pesawat|kapal|bandara|pelabuhan|kendaraan|jalan|angkutan"),
    ("Teknologi & perumahan", r"internet|telepon|komputer|TIK|teknologi informasi|rumah|listrik|perumahan|kepemilikan"),
    ("Lingkungan & bencana", r"bencana|banjir|lingkungan|curah hujan|suhu|iklim|desa"),
    ("Sosial, politik & keamanan", r"kriminal|kejahatan|demokrasi|pemilu|kebahagiaan|sosial|agama|perlindungan"),
]


def norm(w):
    w = re.sub(r"\s*\[w[^\]]*\]", "", str(w)).upper().strip()
    w = re.sub(r"\s+", " ", w).replace("KEPULAUAN ", "KEP. ").replace("KEP ", "KEP. ")
    w = re.sub(r"^(D\.I\.|DAERAH ISTIMEWA|D I|DIY)\s*", "DI ", w).replace("DI DI ", "DI ")
    w = {"NANGGROE ACEH DARUSSALAM": "ACEH", "NAD": "ACEH", "DI. YOGYAKARTA": "DI YOGYAKARTA", "IRIAN JAYA BARAT": "PAPUA BARAT",
         "KEP. BANGKA-BELITUNG": "KEP. BANGKA BELITUNG", "BANGKA BELITUNG": "KEP. BANGKA BELITUNG", "D K I JAKARTA": "DKI JAKARTA",
         "DKI": "DKI JAKARTA", "DI YOGYA": "DI YOGYAKARTA"}.get(w, w)
    return w


def bidang(judul):
    for nama, pola in BIDANG:
        if re.search(pola, judul, re.I):
            return nama
    return "Lainnya"


d = pd.read_parquet("data/olah/panel_bps.parquet", columns=["var_id", "judul", "satuan", "wilayah", "kategori", "frek", "bulan", "nilai"])
d = d[d["bulan"].dt.year.isin(TAHUN)]
peta = {w: norm(w) for w in d["wilayah"].unique()}
d["prov"] = d["wilayah"].map(peta)
nas = d[d["prov"] == "INDONESIA"]
d = d[d["prov"].isin(PROV)]
d["tahun"] = d["bulan"].dt.year
d["kat"] = d["kategori"].str.replace(r"\s*\[k[^\]]*\]", "", regex=True).str.strip()
kunci = ["var_id", "kategori", "frek"]
print(f"   baris provinsi {TAHUN.start}-{TAHUN.stop - 1}: {len(d):,}; variabel {d['var_id'].nunique()}")

tahunan = d.groupby(kunci + ["prov", "tahun"], observed=True)["nilai"].mean().reset_index()
rata = tahunan.groupby(kunci + ["prov"], observed=True).agg(rata=("nilai", "mean"), n_tahun=("tahun", "nunique"),
                                                               th_awal=("tahun", "min"), th_akhir=("tahun", "max")).reset_index()
rata = rata[rata["n_tahun"] >= MIN_TAHUN]
nprov = rata.groupby(kunci, observed=True)["prov"].transform("nunique")
rata = rata[nprov >= MIN_PROV]
info = d.drop_duplicates(kunci)[kunci + ["judul", "satuan", "kat"]]
nas_r = nas.groupby(kunci, observed=True)["nilai"].mean().rename("rata_nasional").reset_index()

baris = []
for k, g in rata.groupby(kunci, observed=True):
    g = g.sort_values("rata", ascending=False)
    if g["rata"].nunique() <= 1:
        continue
    baris.append(dict(zip(kunci, k)) | {
        "jumlah_provinsi": len(g), "tahun": f"{g['th_awal'].min()}-{g['th_akhir'].max()}",
        "TERTINGGI_1": g["prov"].iloc[0], "nilai_1": g["rata"].iloc[0],
        "tertinggi_2": g["prov"].iloc[1], "nilai_2": g["rata"].iloc[1],
        "tertinggi_3": g["prov"].iloc[2], "nilai_3": g["rata"].iloc[2],
        "TERENDAH": g["prov"].iloc[-1], "nilai_terendah": g["rata"].iloc[-1]})
h = pd.DataFrame(baris).merge(info, on=kunci, how="left").merge(nas_r, on=kunci, how="left")
h["bidang"] = h["judul"].map(bidang)
h["frek"] = h["frek"].map({"Y": "tahunan", "Q": "triwulanan", "S": "semester", "M": "bulanan"}).fillna(h["frek"])
h = h[["bidang", "judul", "kat", "satuan", "frek", "tahun", "jumlah_provinsi", "TERTINGGI_1", "nilai_1", "tertinggi_2", "nilai_2",
       "tertinggi_3", "nilai_3", "TERENDAH", "nilai_terendah", "rata_nasional", "var_id"]].rename(columns={"kat": "rincian"})
h = h.sort_values(["bidang", "judul", "rincian"]).reset_index(drop=True)
for c in ["nilai_1", "nilai_2", "nilai_3", "nilai_terendah", "rata_nasional"]:
    h[c] = h[c].round(3)

# juara: berapa kali tiap provinsi jadi tertinggi / terendah (per bidang)
juara = pd.crosstab(h["TERTINGGI_1"], h["bidang"])
juara.insert(0, "TOTAL_juara_1", juara.sum(axis=1))
juara = juara.sort_values("TOTAL_juara_1", ascending=False).reindex(columns=["TOTAL_juara_1"] + sorted(h["bidang"].unique())).fillna(0).astype(int)
juara["kali_TERENDAH"] = h["TERENDAH"].value_counts().reindex(juara.index).fillna(0).astype(int)
juara = juara.reset_index().rename(columns={"TERTINGGI_1": "provinsi"})
# variabel judul unik terbanyak (1 judul bisa punya banyak rincian) -> ringkasan per judul (rincian 'Total/Jumlah/Tidak ada' diutamakan)
utama = h.assign(pr=h["rincian"].str.contains(r"^(tidak ada|total|jumlah|-)$", case=False).map({True: 0, False: 1})) \
         .sort_values(["judul", "pr"]).drop_duplicates("judul").drop(columns="pr")

ket = pd.DataFrame({"keterangan": [
    "Sumber: API resmi BPS (webapi.bps.go.id), domain nasional, diunduh lewat kumpul_bps.py (histori lengkap s/d Nov 2026).",
    f"Rata-rata tahun {TAHUN.start}-{TAHUN.stop - 1}: nilai tahunan per provinsi (rata-rata pengamatan dlm tahun itu) lalu dirata-rata antar tahun.",
    f"Provinsi dihitung kalau punya >= {MIN_TAHUN} tahun data; variabel dihitung kalau >= {MIN_PROV} provinsi.",
    "TERTINGGI belum tentu BAIK: pengangguran, kemiskinan, harga, kematian -> lihat juga kolom TERENDAH.",
    "TAHUN 2026 BELUM LENGKAP: data bulanan/triwulanan s/d yang sudah terbit (umumnya s/d Sep-Okt 2026); data tahunan 2026 sebagian besar belum ada (kolom tahun = rentang yang benar-benar ada).",
    "4 provinsi Papua pemekaran 2022 hanya punya data beberapa tahun -> sering kalah syarat 3 tahun / angka 'Papua' sebelum 2022 masih gabungan.",
    "Bidang = pengelompokan OTOMATIS dari kata di judul (bisa meleset; kolom judul yg menentukan).",
    "Lembar: ringkasan_per_judul (1 baris per tabel BPS), semua_rincian (setiap rincian/kategori), juara_per_provinsi (hitungan).",
    f"Dibuat: {datetime.now():%Y-%m-%d %H:%M} WIB"]})
out = Path.home() / "Downloads" / f"Peringkat_Provinsi_Semua_Bidang_BPS_2020-{SAMPAI}_{datetime.now():%Y-%m-%d}.xlsx"
with pd.ExcelWriter(out, engine="openpyxl") as w:
    juara.to_excel(w, sheet_name="juara_per_provinsi", index=False)
    utama.to_excel(w, sheet_name="ringkasan_per_judul", index=False)
    h.to_excel(w, sheet_name="semua_rincian", index=False)
    ket.to_excel(w, sheet_name="keterangan", index=False)
print(f"💾 {out}")
print(f"   {h['judul'].nunique()} judul tabel, {len(h):,} rincian; bidang: {utama['bidang'].value_counts().to_dict()}")
print(juara.head(12).to_string(index=False))

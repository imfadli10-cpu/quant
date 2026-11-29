# Pra-registrasi riset #68: "FEARS Indonesia" dari Wikipedia bahasa Indonesia → pantulan saham IDX 2 hari

Ditulis 29 Nov 2026 SEBELUM hubungan FEARS-return dilihat (yang sudah dilihat: rata-rata pembaca per tahun & lonjakan Resesi/PHK 2020 = cek hidup data).

## Dugaan & alasan
- Da-Engelberg-Gao 2015 (RFS, "The Sum of All FEARS"): indeks pencarian kata cemas ekonomi (resesi, inflasi, PHK, kebangkrutan...) → return pasar
  hari itu RENDAH lalu BERBALIK naik 1–2 hari berikutnya (sentimen investor ritel; tekanan jual sementara). Efek terkuat di saham yang dipegang ritel.
- IDX ritel dominan → mekanisme masuk akal. Pengganti Google = pembaca Wikipedia bahasa Indonesia (kelompok 'takut', 24 artikel, ditetapkan
  di kumpul_wiki_ekonomi.py SEBELUM riset ini).
- Bantahan: pembaca Wikipedia ≠ penjual saham; artikel Wikipedia dibaca pelajar (musim ujian/sekolah); hanya 2015-07..2018 di data latih (~850 hari).
  Perkiraan jujur: |t| < 2.

## Konstruksi (semua statistik normalisasi dari data LATIH saja)
- Per artikel kelompok 'takut': Δ_t = ln(1+v_t) − ln(1+v_{t−1}) (hari kalender UTC). Buang efek hari-dalam-minggu (rata-rata Δ per hari-minggu,
  dihitung ≤ 2018), dipotong ±5% ekor (persentil ≤ 2018), dibagi sb ≤ 2018. FEARS_t = rata-rata artikel yang punya data.
- Relatif: FEARS_REL_t = FEARS_t − rata-rata Δ ter-standar artikel kelompok investasi+konsumen (menyingkirkan kejutan seluruh platform: gangguan,
  bot, tren penurunan pembaca).
- Waktu: pembaca hari d (UTC) baru lengkap 07:00 WIB d+1 → hanya d = hari bursa; T1 = hari bursa pertama > d. RETURN UJI = tutup T1 → tutup T3
  (2 hari bursa sesudah sinyal diketahui & bisa ditransaksikan). Keranjang = 30 saham likuid (riset #15), return bobot sama.

## Uji (|t| > 3, dua arah)
- U1: kemiringan return(T1→T3) ~ FEARS_REL_d; t Newey-West 2 lag. Dugaan + (pantulan).
- Info (bukan kriteria): return tutup d → tutup T1 (tidak bisa ditransaksikan, mekanisme 'hari itu turun'; dugaan −); versi FEARS mentah; paruh waktu.
- Jendela berakhir <= 2018-12-31; data uji 2019+ DIKUNCI.

## Uji kode
`--tes-tiruan` (return T1→T3 palsu = +0,3% × FEARS_REL + derau sb 1,5%) terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` → IDENTIK.

## Adendum (SEBELUM data asli): skala tes tiruan & daya uji
835 hari latih (2015-07-03..2018-12-21), 24 artikel takut, 31 pembanding. Sb FEARS_REL = 0,295 → tiruan '+0,3% × FEARS_REL' = 0,09% per sb (terlalu
kecil, t +0,71). Tes tiruan diganti '+0,3% per 1 SB'. Simulasi (derau 1,5% per 2 hari): efek 0,05%/sb → |t|>3 3%; 0,10% → 14%; 0,20% → 76%; 0,30% → 100%.
Acak (benih 68) U1 t −0,95. Desain uji TIDAK diubah.

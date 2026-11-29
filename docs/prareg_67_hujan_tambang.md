# Pra-registrasi riset #67: hujan di WILAYAH TAMBANG sendiri → saham tambang bulan berikutnya (penampang)

Ditulis 29 Nov 2026 SEBELUM hubungan hujan-return dilihat (yang sudah dilihat: rata-rata hujan per titik & kewajaran ENSO di titik sawit).

## Dugaan & alasan
- Tambang terbuka (batu bara Kalimantan/Sumsel, nikel Sulawesi/Maluku Utara, timah Bangka) berhenti/melambat saat hujan lebat (jalan angkut,
  pit tergenang, tongkang tertahan; La Nina 2010–11 & 2022 menekan produksi batu bara Indonesia). Produksi bulanan BARU diumumkan di laporan
  kuartalan / operasional 1–2 bulan kemudian → kemungkinan pasar terlambat (Hirshleifer dkk.: informasi 'tidak mencolok' diserap lambat).
- Dugaan: anomali hujan bulan m di wilayah tambang SENDIRI → abnormal return saham itu NEGATIF di bulan berikutnya.
- Bantahan: dampak ke laba kecil/ sementara (stok & kontrak), harga komoditas dunia jauh lebih dominan; ERA5 25 km & koordinat kasar
  (titik tak persis di pit); hanya ~10–13 saham → daya uji rendah. Perkiraan jujur: |t| < 2.

## Peta saham → titik (DITETAPKAN SEKARANG; perkiraan lokasi tambang utama, diakui kasar)
- Batu bara: ADRO→kalsel_tabalong; PTBA→sumsel_muaraenim; BUMI→rata(kaltim_sangatta, kalsel_tanbu); ITMG→kaltim_kukar; INDY→kaltim_kukar;
  HRUM→kaltim_kukar; BSSR→kaltim_kutim(titik sawit Kutai Timur); GEMS→kalsel_tabalong; TOBA→kaltim_kukar; KKGI→kaltim_kukar; MBAP→kaltim_kukar;
  DOID (kontraktor BUMA)→rata(kaltim_berau, kalsel_tanbu, kaltim_kukar).
- Nikel: INCO→sulsel_sorowako; ANTM→rata(sultra_kolaka, malut_weda); NCKL→malut_obi; MBMA→sulteng_morowali (dua terakhir IPO 2022/2023 → tak ada di latih).
- Timah: TINS→babel_bangka.

## Sinyal & waktu
- Hujan bulanan per titik (Σ hujan_mm), z = (x − rata bulan kalender 1990–2018) / sb bulan kalender 1990–2018 (statistik iklim ≤ 2018 saja).
- ERA5 terlambat ~7 hari → hujan bulan m DIANGGAP diketahui tgl 10 bulan m+1. Return = tutup hari bursa pertama >= tgl 10 bulan m+1 → tutup hari
  bursa pertama >= tgl 10 bulan m+2; abnormal = saham − keranjang 30 likuid (riset #15). Saham butuh harga sah di kedua ujung.
- Jendela berakhir <= 2018-12-31; data uji 2019+ DIKUNCI.

## Uji (|t| > 3, dua arah)
- U1 Fama-MacBeth: tiap bulan (>= 5 saham), kemiringan abnormal ~ z (OLS penampang); t = rata-rata kemiringan / galat bakunya antar bulan.
- U2 'saham basah − saham kering': tiap bulan rata-rata abnormal saham z > +1 dikurangi saham z < 0 (bulan dgn >= 1 saham di tiap kelompok); t antar bulan.
- Info: bulan YANG SAMA (hujan m → return bulan m kalender) = cek mekanisme; per komoditas (batu bara saja); paruh waktu.

## Uji kode
`--tes-tiruan` (abnormal palsu = −2% × z + derau) terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` → IDENTIK.

## Hasil tes kode (SEBELUM data asli)
1.992 saham-bulan, 15 saham (NCKL/MBMA belum IPO), 158 bulan FM 2005-09..2018-10, median 11 saham/bln. Tiruan −2% × z (derau 10%): U1 t −1,55 (DAYA UJI
RENDAH: banyak saham berbagi titik Kukar → variasi z antar saham dalam sebulan kecil), U2 t −3,56; acak: U1 +1,59, U2 −0,13. Desain TIDAK diubah.

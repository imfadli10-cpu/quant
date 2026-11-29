# Pra-registrasi riset #66: NERACA AIR wilayah kebun sawit → saham sawit IDX 6 bulan berikutnya

Ditulis 29 Nov 2026 SEBELUM histori hujan wilayah kebun selesai diunduh & SEBELUM return dilihat.

## Dugaan & alasan (DUA ARAH)
- Agronomi: hasil tandan sawit turun 4–12 bulan setelah stres air; kekeringan > 8 minggu menekan pembungaan 12 bulan berikutnya
  (USDA FAS 2015 'Indonesia: El Nino'); jendela kritis 5–6 bln (gagal tandan) & 10–12 bln (aborsi bunga) sebelum panen (studi Sumatra,
  Oettli dkk. 2018 Sci. Rep.); air = faktor utama variasi hasil di kebun Indonesia yang dikelola baik (studi 2022). El Nino 1997/98 → hasil −20%.
- Pasar: (a) volume produksi emiten TURUN (−) TAPI (b) harga CPO NAIK karena pasokan Indonesia+Malaysia (~85% dunia) berkurang (+).
  Neto untuk saham tidak jelas → uji DUA ARAH. Keunggulan data ini dibanding #16 (indeks El Nino samudra, gagal): diukur LANGSUNG di
  14 wilayah kebun (bukan proksi samudra) & memakai neraca air (hujan − penguapan), bukan hujan saja.
- Bantahan: informasi cuaca publik & dipantau analis sawit (USDA, MPOB, broker) → kemungkinan sudah di harga (#3, #16, #24: pasar
  menyerap info komoditas yang mencolok). Daya uji rendah (~28 jendela 6 bulan tanpa tumpang tindih). Perkiraan jujur: |t| < 2.

## Data & sinyal
- `raw/histori/hujan_komoditas` (ERA5, Open-Meteo), 14 titik `komoditas == 'sawit'`. Neraca bulanan per titik = Σ(hujan_mm − et0_mm).
- Anomali = neraca − rata-rata bulan kalender yang sama 1990–2018, dibagi simpangan bakunya (statistik HANYA dari ≤ 2018), lalu dirata-rata
  14 titik → A[m]. SINYAL D[m] = rata-rata A[m−11..m] (kekeringan 12 bulan terakhir; negatif = kering).
- Ketersediaan: ERA5 terlambat ~7 hari → D[m] diketahui pertengahan bulan m+1 → MASUK tutup hari bursa pertama bulan m+2 (konservatif).
- Return: keranjang sawit (bobot sama, sama dgn #16: AALI, LSIP, SGRO, SIMP, BWPT; harga Yahoo dibersihkan `bersih_idx`) − keranjang 30 likuid
  (riset #15), 6 bulan (awal bulan m+2 → awal bulan m+8). Jendela berakhir <= 2018-12-31; data uji 2019+ DIKUNCI.

## Uji (|t| > 3, dua arah)
- U1: kemiringan (sawit − pasar, 6 bln) ~ D[m]. t = yang TERKECIL dari (a) Newey-West 6 lag semua bulan, (b) OLS hanya jendela tanpa tumpang
  tindih (tiap 6 bulan) — pelajaran #16 (sinyal persisten + jendela tumpang tindih → t NW terlalu optimis).
- Info (mekanisme, bukan kriteria): kemiringan perubahan log harga sawit IMF/FRED (`raw/makro` PPOILUSDM) 6 bln yang sama ~ D (dugaan: negatif);
  korelasi D dgn ONI (cek kewajaran: El Nino = kering); D di 1997, 2006, 2015, 2019 (harus sangat negatif).

## Uji kode
`--tes-tiruan` (return sawit−pasar palsu = −3% × D + derau) terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` → IDENTIK.

## Adendum & hasil tes kode (29 Nov 2026, SEBELUM return asli dilihat)
- Kode awal mensyaratkan >= 3 saham sawit per jendela (TIDAK ada di pra-registrasi) → sampel baru mulai 2007 (SGRO IPO 2007-06, BWPT 2009, SIMP 2011
  di data Yahoo). Diubah ke >= 2 saham (AALI & LSIP sejak 2002-05) supaya sampel penuh 2002–2018. Diputuskan dari CAKUPAN data, bukan hasil.
- Kewajaran sinyal (data hujan, bukan return): neraca air Agu–Okt kebun sawit terkering 2015, 1997, 2026, 2006, 1994, 2002 (El Nino);
  terbasah 2022, 2021, 2017, 2020, 1998 (La Nina) → data ERA5 wilayah kebun menangkap ENSO dgn benar.
- Simulasi daya uji (300 dunia, return bulanan acak sb 6% dijumlah 6 bln, jendela 2007–2018): |t| > 3 tanpa efek 3%; efek −0,10/+1 D → 7%;
  −0,20 → 35%; −0,40 → 86%. Sb D ≈ 0,34 → hanya efek ≳ 7% per 6 bln per 1 sb kekeringan yang bisa terdeteksi. DAYA UJI RENDAH.
- Tes tiruan pra-registrasi (−3% × D) TERLALU KECIL untuk terdeteksi (t −1,23) — sesuai simulasi; tes acak benih 66 kebetulan t_tanpa_tumpang +4,4
  tapi t dipakai (minimum) −0,18 → aturan 't terkecil' melindungi.

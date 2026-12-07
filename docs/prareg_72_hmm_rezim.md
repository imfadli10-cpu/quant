# Pra-registrasi riset #72: MODEL MARKOV TERSEMBUNYI (HMM) rezim IHSG → S2 bulan depan — data LATIH saja

Ditulis 7 Des 2026 SEBELUM skrip dijalankan pada data asli. Skrip: `riset_72_hmm_rezim.py`.
Yang sudah dilihat: HANYA mutu data IHSG harian ≤ 2018 (lompatan > 8% = krisis 1997–98, bom Bali 14-10-2002, Okt 2008 = nyata;
celah > 7 hari = libur Lebaran). Hubungan rezim ↔ S2 BELUM dilihat. Terkait #40 (Daniel-Moskowitz, bearish 24 bln → S2 − semesta
−1,64%/bln t −1,0, daya uji rendah) & #53 (porsi-vol) → dihitung sbg uji TAMBAHAN (multiple testing), bukan konfirmasi independen.

## Dasar
- Baum, Petrie, Soules & Weiss (1970): algoritma Baum-Welch (EM) utk HMM — akar Renaissance (Zuckerman 2019).
- Hamilton (1989): regime switching; Ang & Bekaert (2002 RFS); Kritzman, Page & Turkington (2012 FAJ): HMM 2 keadaan (tenang vs
  bergejolak) utk strategi dinamis; Nystrup, Madsen & Lindström (2015/2018): alokasi berbasis HMM.
- Daniel & Moskowitz (2016 JFE): momentum crash terjadi pada rezim bergejolak/bearish saat pasar memantul.
- Daniel, Jagannathan & Kim (2019, NBER WP 25826 "A Hidden Markov Model of Momentum"): keadaan "turbulen" HMM memprediksi crash momentum.
- Bantahan diakui di depan: HMM sering TERLAMBAT mengenali pergantian rezim (probabilitas tersaring, bukan dihaluskan); S2 long-only −
  semesta hanya separuh WML; data latih punya sedikit episode krisis (2005–2018: 2008, 2013 taper, 2015) → daya uji kemungkinan rendah.

## Dugaan
Saat HMM menilai IHSG berada di keadaan TURBULEN (varians tinggi), S2 (dekat puncak 52 minggu) − semesta bulan depan LEBIH RENDAH
(kemiringan NEGATIF), karena saham "pemenang" tertinggal saat pemantulan pasca-gejolak.

## Aturan (tanpa penyetelan)
- Input: log return HARIAN IHSG (`raw/harga/IHSG.parquet`, Close) sejak 1990-04.
- HMM Gaussian 1 dimensi, 2 keadaan (hmmlearn GaussianHMM, kovarians 'full', n_iter 200, 10 inisialisasi acak benih tetap → pilih
  log-likelihood tertinggi). DILATIH ULANG tiap akhir bulan t dgn SEMUA data s/d t (jendela berkembang; min 1.500 hari).
- Keadaan "turbulen" = keadaan dgn varians lebih besar. p(t) = probabilitas TERSARING (forward) keadaan turbulen pada hari bursa
  terakhir ≤ t (= baris terakhir posterior; tidak memakai data sesudah t).
- Kerangka S2 = #13 V0 / #71 PERSIS (semesta #2, 20% teratas S2 bobot sama, beli tutup hari bursa pertama t+1, tahan 1 bln).
- D(t+1) = return KOTOR S2 − semesta bobot sama (bulan pegang). U(t+1) = semesta bobot sama.

## Uji (ditetapkan sekarang)
- **U1 (PENENTU, SATU):** OLS D(t+1) = a + b·p(t), galat White HC0. LOLOS bila t(b) < −3.
- U2 (info, dua arah): U(t+1) = a + b·p(t), t White.
- U3 (info): strategi "S2 kalau p < 0,5, semesta kalau p ≥ 0,5" (gaya s2p), biaya B (0,4% + 1,2 × tick historis/harga asli) − S2 bersih: rata & t.
- Info: porsi bulan turbulen, rezim per tahun, paruh waktu U1, pembanding sederhana = z volatilitas realisasi 63 hari IHSG
  (apakah HMM menambah sesuatu di atas vol biasa?), korelasi p dgn penanda bearish #40.

## Keputusan
- U1 lolos → paper trading EKSPERIMEN `s2hmm` (aturan U3 dibekukan; tanpa uang). Gagal → "belum terbukti dgn desain ini"; S2 resmi TIDAK diubah.
- Data uji 2019+ TIDAK dibuka (S2 sudah memakainya).

## Uji kode (SEBELUM data asli)
- `--tes-tiruan`: IHSG PALSU dari HMM 2 keadaan diketahui (tenang: rata +0,08%/hari sb 1%; turbulen −0,10% sb 2,5%; bertahan 0,99/0,97)
  + D PALSU = −3% × porsi hari turbulen di bulan t+1 + derau N(0; 3,5%) → kemiringan negatif HARUS terdeteksi; juga ketepatan keadaan
  tersaring vs keadaan benar (DAYA UJI).
- `--tes-kosong`: sama tapi D = derau saja → t ≈ 0.
- `--potong-data` (file dipotong 2018-12-31) → p(t) & U1 IDENTIK.

## Hasil tes kode & DAYA UJI (data palsu, SEBELUM hasil data asli dibuka)
| Tes | ketepatan keadaan tersaring | b (per p = 1) | t U1 |
|---|---|---|---|
| kosong (D = derau 3,5%) | 91% | +0,93% | +1,25 |
| tiruan efek −3%/bln turbulen | 91% | −1,04% | −1,38 |
| tiruan efek −8%/bln turbulen | 91% | −4,32% | −4,78 |

- Mesin HMM BENAR (keadaan tersembunyi dikenali 91%; arah terdeteksi). Tapi kemiringan teramati ≈ 1/3–1/2 efek sebenarnya karena keadaan HARI t
  hanya sebagian bertahan sepanjang bulan t+1 (bertahan 0,97/hari turbulen → rata-rata ~1 bulan).
- DAYA UJI: t ≈ −0,9 per 1% efek → ambang t < −3 butuh efek ≳ 5%/bln saat turbulen. Perkiraan #40 (~3%) TIDAK akan lolos walau nyata.
- Uji penentu TIDAK diubah; hasil negatif dibaca "daya uji rendah", BUKAN "HMM tidak berguna". (Tes dgn efek 8% ditambahkan SETELAH tes 3%,
  hanya utk mengukur daya uji; skrip `EFEK=` di variabel lingkungan.)
- Catatan: `--potong-data` sudah dijalankan bersamaan tes ini; hasilnya BELUM dibaca saat bagian ini ditulis.

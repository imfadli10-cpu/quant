# Pra-registrasi riset #65: momentum "TEMAN" dari jaringan korelasi (connected-firm momentum) di IDX

Ditulis 29 Nov 2026 SEBELUM hubungan teman-return dihitung.

## Dugaan & alasan
- Cohen-Frazzini 2008 (rantai pasok), Menzly-Ozbas 2010, Anton-Polk 2014 (pemilik bersama), Ali-Hirshleifer 2020 JFE ("shared analyst
  coverage": momentum perusahaan TERHUBUNG lebih kuat dari momentum industri): informasi menyebar lambat antar saham yang berhubungan ekonomi.
- Di IDX tidak ada data rantai pasok/kepemilikan/analis bersama → hubungan diukur dari DATA: korelasi return HARIAN RESIDUAL (dikurangi rata-rata
  semesta hari itu) 250 hari terakhir. 10 tetangga dgn korelasi tertinggi = "teman" (analisis jaringan / graf k-tetangga).
- Bedanya dgn #59 (sektor Yahoo statis, 8 sektor, t +1,40): teman dinamis & rinci, tanpa info masa depan (peta sektor 2026).
- Bantahan: teman berkorelasi tinggi bergerak BERSAMAAN (bukan berurutan) → info sudah masuk harga; momentum 1 bulan sendiri (#2/#59 t +3,6)
  bisa menjelaskan semuanya (dikontrol di U2). Perkiraan jujur: U1 t 1–3, U2 lebih lemah, U3 gagal (perputaran tinggi).

## Definisi (kerangka #13: semesta #2 `lolos`, sinyal akhir bulan i, beli tutup hari bursa pertama bulan i+1, tahan 1 bulan, biaya B)
- r0[i] = harga_akhir[i]/harga_akhir[i−1] − 1 (return bulan sinyal, BUKAN ret_pegang[i−1]).
- Residual harian = return saham − rata-rata return saham semesta `lolos` bulan i pada hari itu; jendela 250 hari bursa s/d akhir bulan i;
  pasangan butuh >= 200 hari sama-sama sah. TEMAN(s) = 10 saham semesta lain dgn korelasi residual tertinggi (dan > 0).
- PEER[i, s] = rata-rata r0 teman. Bulan dipakai kalau >= MIN_SAHAM (#13) saham punya PEER, r0, S1.

## Uji
- U1 (|t| > 3, dugaan +): IC peringkat(PEER, ret_pegang), rata-rata per bulan, t biasa.
- U2 (|t| > 3, dugaan +): Fama-MacBeth peringkat: ret ~ PEER + r0 sendiri + S1 (12-1); t koefisien PEER.
- U3 (t > +3 saja): beli 20% PEER teratas (bobot sama) BERSIH biaya B − semesta.
- Info: korelasi residual rata-rata dgn teman, porsi teman se-sektor Yahoo (cek kewajaran: teman harus sering se-sektor), koef r0 & S1, paruh.

## Uji kode
`--tes-tiruan` (return palsu + 0,5 × PEER) terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` → IDENTIK. Data uji 2019+ DIKUNCI.

## Hasil tes kode (SEBELUM data asli)
158 bulan latih (2004-12..2018-10), semesta median 98. Korelasi residual rata-rata dgn 10 teman +0,16; teman se-sektor 23% (acak ~9%) → jaringan
menangkap struktur nyata tapi lemah. Tiruan +0,5 × PEER → U1 t +18,1, U2 t +16,2, U3 t +9,8; acak → U1 −0,92, U2 −0,28, U3 −5,95 (biaya 1,03%/bln
→ aturan U3 t > +3 benar). Desain TIDAK diubah.

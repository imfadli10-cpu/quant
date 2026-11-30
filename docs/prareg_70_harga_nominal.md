# Pra-registrasi riset #70: ILUSI HARGA NOMINAL (saham 'murah' per lembar) di IDX

Ditulis 30 Nov 2026 SEBELUM hubungan harga nominal–return dilihat.

## Dugaan & alasan
- Birru-Wang 2016 (JFE, "Nominal price illusion"): investor menganggap saham berharga nominal rendah punya 'ruang naik' lebih besar → saham murah
  dinilai terlalu tinggi & return ke depan LEBIH RENDAH. Kumar 2009 / Bali-Cakici-Whitelaw 2011: preferensi 'lotre' terkonsentrasi di saham murah.
- IDX: ritel dominan, satuan lot 100 lembar membuat saham murah 'terjangkau', budaya 'saham gocap' → mekanisme kuat. Dugaan: IC(log harga, r) > 0.
- Bantahan: harga nominal berkorelasi dgn ukuran & likuiditas (dikontrol sebagian lewat median nilai transaksi; kapitalisasi pasar tidak tersedia
  padat sebelum 2018); saham murah juga sering 'terkunci' ARB/ARA; #12 S4 (lotre) lemah. Perkiraan jujur: U1 t 1–3, U2 lebih lemah.

## Definisi (kerangka #13: semesta #2 `lolos`, sinyal akhir bulan, beli tutup hari bursa pertama m+1, tahan 1 bulan, biaya B)
- HARGA = harga yang BENAR-BENAR diperdagangkan (Close Yahoo dibalik penyesuaian split-nya: `biaya_idx.harga_asli` + raw/aksi_idx), akhir bulan i.
  Tanpa pembalikan ini, harga lama tampak lebih murah krn split SESUDAHNYA = info masa depan.
- P = log(HARGA).

## Uji
- U1 (|t| > 3, dua arah; dugaan +): IC peringkat(P, ret_pegang) rata-rata per bulan.
- U2 (|t| > 3): Fama-MacBeth peringkat: ret ~ P + S1 + S2 + log(median nilai transaksi 60 hari); t koefisien P.
- U3 (t > +3 saja): semesta TANPA 20% saham termurah (bobot sama) BERSIH biaya B − semesta (strategi 'hindari saham murah').
- Info: korelasi peringkat P dgn log median nilai; kuintil P (K1 termurah..K5); paruh waktu.

## Uji kode & kebocoran
`--tes-tiruan` (return palsu + 1% × z(P)) terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` → IDENTIK. CATATAN: pada `--potong-data`, file
raw/aksi_idx TIDAK dipotong (hanya metadata untuk mengembalikan harga transaksi asli; Yahoo sudah menerapkan split sesudah 2018 ke data harga
kita, jadi membaliknya butuh daftar split itu — bukan informasi return masa depan). Data uji 2019+ DIKUNCI.

## Hasil tes kode (SEBELUM data asli)
158 bulan latih (2004-12..2018-10), semesta median 98, harga asli median Rp1.304, korelasi peringkat P–likuiditas +0,52. Tiruan +1% × z(P): U1 t +8,56,
U2 t +7,40, U3 t +2,56 (DAYA UJI U3 RENDAH: hanya 20% semesta yang ditukar); acak: U1 −1,42, U2 −0,64, U3 −4,78 (biaya 0,13%/bln; aturan t > +3 benar).

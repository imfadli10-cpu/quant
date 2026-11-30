# Pra-registrasi riset #71: S2 dengan SARINGAN HARGA NOMINAL (buang 40% termurah) vs S2 asli — data LATIH saja

Ditulis 30 Nov 2026 SETELAH #70 (yang menemukan IC harga nominal t +5,3; K1–K2 termurah +0,68/+0,79%/bln vs K3–K5 ~+1,6%) dan SEBELUM varian ini dihitung.
Ini TINDAK LANJUT dari temuan — dihitung sbg uji tambahan (multiple testing), bukan konfirmasi independen.

## Dugaan & alasan
- S2 (dekat puncak 52 minggu) memilih saham yang ritel kejar; jika saham murah tertinggal karena ilusi harga (Birru-Wang 2016), membuang saham murah
  sebelum memilih S2 mungkin menaikkan return S2.
- Bantahan: S2 & harga nominal berkorelasi (saham dekat puncak cenderung tidak murah?) → manfaat kecil; mengecilkan semesta menaikkan perputaran;
  temuan #70 bisa sebagian efek ukuran. Perkiraan jujur: selisih t < 2.

## Desain (kerangka #13, biaya B, S2 resmi TIDAK diubah)
- S2 ASLI: 20% teratas S2 di semesta #2 (`lolos`), bobot sama (N = jumlah saham itu).
- S2H: semesta dibatasi saham dgn harga TRANSAKSI ASLI >= persentil 40 semesta bulan itu (`biaya_idx.harga_asli`), lalu N saham S2 teratas
  (jumlah saham SAMA dgn S2 asli supaya adil).
- Ukuran: D = (S2H bersih) − (S2 asli bersih) per bulan.

## Keputusan (ditetapkan sekarang, SATU ukuran)
- t(D) > +2 DAN rata-rata D > 0 → S2H jadi PAPER TRADING EKSPERIMEN `s2h` (tanpa uang; dinilai maju). Selain itu: tidak dipakai.
- Info: S2H bersih − semesta (t), perputaran & biaya, overlap pilihan S2 vs S2H, paruh waktu.

## Uji kode
`--tes-tiruan` (return palsu: saham termurah 40% −2%/bln) → D positif & terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` → IDENTIK (aksi_idx tidak dipotong, sama #70).

## Hasil tes kode (SEBELUM data asli)
Pemilihan S2 disamakan PERSIS dgn S2 resmi #13 V0 (keempat sinyal sah; qcut atas rank 'first' — nilai kembar S2 = 1,0 di Nov 2004 sempat membuat
'rank pct > 0,8' memilih 0 saham). 158 bulan, median 20 saham, overlap S2 vs S2H 76%. Tiruan (40% termurah −2%/bln) → D +0,57%/bln t +4,11;
acak → D +0,10% t +0,69. CATATAN: S2H biaya 0,45% vs S2 0,63%/bln (saham murah = tick/harga besar) → sebagian D adalah PENGHEMATAN BIAYA nyata.

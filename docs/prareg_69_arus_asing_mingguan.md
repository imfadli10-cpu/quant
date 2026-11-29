# Pra-registrasi riset #69: ARUS ASING MINGGUAN di pasar saham (siaran pers BI) → saham Indonesia minggu berikutnya

Ditulis 30 Nov 2026 SEBELUM hubungan arus-return dilihat (yang sudah dilihat: cek urai data — jumlah rilis, ekstrem −16,04/+9,96 T, identitas,
jumlah mingguan vs YTD).

## Dugaan & alasan
- Froot-O'Connell-Seasholes 2001 (JFE): arus investor asing ke pasar berkembang PERSISTEN dan memprediksi return positif ke depan; Richards 2005
  (JFQA, Asia): pembelian bersih asing berdampak harga & berlanjut. Investor asing = informasi/likuiditas besar; ritel domestik menyusul (feedback).
- Bantahan: (a) arus = reaksi terhadap return (feedback trading) → info sudah di harga minggu yang sama; (b) #54 (arus asing SBN) → saham gagal;
  (c) data hanya Senin–Kamis pasar reguler; (d) latih pendek. Perkiraan jujur: U1 t 0,5–2.

## Pembagian (data 2020-03..2026-02 seluruhnya periode uji global → pembagian SENDIRI, ditetapkan sekarang)
- LATIH: rilis 2020-03-20 .. jendela return berakhir <= 2022-12-31 (~140 minggu). UJI: 2023+ DIKUNCI (dibuka hanya kalau lolos latih, aturan terpisah).

## Sinyal & waktu
- F_w = `mingguan_saham` (Rp T, beli +) rilis Jumat minggu w (data transaksi Senin–Kamis w). Z_w = F_w / sb(F) LATIH (dibatasi ±3).
- MASUK tutup hari bursa PERTAMA SESUDAH tanggal rilis (biasanya Senin; Jumat dilewati = konservatif, jam rilis tak diketahui);
  KELUAR 5 hari bursa kemudian. Return = keranjang 30 likuid (riset #15, bobot sama).

## Uji (|t| > 3, dua arah)
- U1: kemiringan return(masuk→keluar) ~ Z_w; t Newey-West 1 lag. Dugaan + (arus berlanjut).
- Info (bukan kriteria): (i) kewajaran minggu SAMA: return keranjang Senin–Kamis w (tutup Jumat w−1 → tutup Kamis w) ~ Z_w (dugaan kuat +);
  (ii) autokorelasi Z_w (persistensi arus); (iii) versi total (saham+SBN+SRBI); (iv) paruh waktu.

## Uji kode
`--tes-tiruan` (return palsu = +0,5% × Z + derau sb 2,5%) terdeteksi; `--tes-kosong` ≈ 0; `--potong-data` (buang data > 2022) → IDENTIK.

## Hasil tes kode (SEBELUM data asli)
126 minggu latih (2020-03-20..2022-12-16), sb arus saham 3,05 T/mg, autokorelasi Z +0,11. Tiruan +0,5%/z (derau 2,5%) → t +3,84 (paruh 1,3/3,6);
acak → t +1,27. Daya uji: hanya efek ≳ 0,5% per minggu per 1 sb yang terdeteksi. Desain TIDAK diubah.

"""Dataset tugas vektor & matriks: pengeluaran makanan per kapita seminggu, 514 kab/kota, 2025 (BPS). Hasil: Downloads/TUGAS KELOMPOK PENGELUARAN MAKANAN 2025/"""
import base64
import re
from pathlib import Path

import pandas as pd

OUT = Path.home() / "Downloads" / "TUGAS KELOMPOK PENGELUARAN MAKANAN 2025"
OUT.mkdir(exist_ok=True)
V = [("2109", "X1_Padi", "Padi-padian"), ("2551", "X2_Ikan", "Ikan/udang/cumi/kerang"), ("2553", "X3_Daging", "Daging"),
     ("2555", "X4_TelurSusu", "Telur dan susu"), ("2557", "X5_Sayur", "Sayur-sayuran"), ("2559", "X6_Buah", "Buah-buahan"),
     ("2123", "X7_MakananJadi", "Makanan dan minuman jadi"), ("2124", "X8_Rokok", "Rokok dan tembakau")]
p = pd.read_parquet("data/olah/panel_bps.parquet")
p = p[(p["frek"] == "Y") & (p["bulan"].dt.year == 2025)]
kol, ket = {}, []
for v, n, label in V:
    d = p[p["var_id"] == v]
    d = d[d["kategori"].str.strip() == d["kategori"].str.strip().str.upper()]        # baris TOTAL kelompok (huruf besar semua)
    assert len(d) == 514 and not d["wilayah"].duplicated().any()
    kol[n] = d.set_index("wilayah")["nilai"]
    ket.append({"Variabel": n, "Arti": f"Rata-rata pengeluaran per kapita seminggu untuk {label.lower()}", "Satuan": "Rupiah/kapita/minggu",
                "Kelompok dipilih di tabel BPS": d["kategori"].iloc[0].strip(), "Judul tabel BPS": " ".join(d["judul"].iloc[0].split()),
                "Link": "https://www.bps.go.id/id/statistics-table/2/" + base64.b64encode(f"{v}#2".encode()).decode() + "/"
                + re.sub(r"[^a-z0-9]+", "-", d["judul"].iloc[0].lower()).strip("-") + ".html"})
t = pd.DataFrame(kol).rename_axis("KabKota").reset_index()
assert t.shape == (514, 9) and not t.isna().any().any()
t.to_csv(OUT / "data_pengeluaran_makanan_2025.csv", index=False)
with pd.ExcelWriter(OUT / "data_pengeluaran_makanan_2025.xlsx", engine="openpyxl") as w:
    t.to_excel(w, sheet_name="data", index=False)
    pd.DataFrame(ket).to_excel(w, sheet_name="variabel_dan_sumber", index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes = "B2"
        for c in ws.columns:
            ws.column_dimensions[c[0].column_letter].width = min(80, max(len(str(x.value or "")) for x in c) + 2)
(OUT / "vektor_matriks.R").write_text('''# Vektor rata-rata, kovarians, korelasi, generalized variance (operasi matriks)
data <- read.csv(file.choose())          # pilih data_pengeluaran_makanan_2025.csv
X <- as.matrix(data[, -1]) / 1000        # buang nama daerah; satuan jadi RIBU rupiah
n <- nrow(X); p <- ncol(X)
satu <- matrix(1, n, 1)                  # vektor berisi angka 1

# 1. Vektor rata-rata: xbar = (1/n) X'1
xbar <- (1/n) * t(X) %*% satu
round(xbar, 2)

# 2. Matriks kovarians: S = (1/(n-1)) (X - 1 xbar')' (X - 1 xbar')
D <- X - satu %*% t(xbar)
S <- (1/(n-1)) * t(D) %*% D
round(S, 2)

# 3. Matriks korelasi: R = V^(-1/2) S V^(-1/2)
Vinv <- diag(1 / sqrt(diag(S)))
R <- Vinv %*% S %*% Vinv
dimnames(R) <- dimnames(S)
round(R, 2)

# 4. Generalized variance: determinan S (dan determinan R)
det(S)
det(R)

# Cek dengan fungsi bawaan R (harus TRUE semua)
all.equal(as.vector(xbar), as.vector(colMeans(X)))
all.equal(S, cov(X))
all.equal(R, cor(X))
''', encoding="utf-8")
print("OK", OUT); print("\n".join(k["Link"] for k in ket))

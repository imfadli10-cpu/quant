# -*- coding: utf-8 -*-
"""
TUGAS MANDIRI: Imputasi Missing Values & Penanganan Data Tidak Seimbang (SMOTE dan Tomek Links)
Dataset : FDA Adverse Event Reporting System (FAERS) - Q4 2025 (U.S. Food and Drug Administration)
          385.288 laporan efek samping obat, Oktober-Desember 2025
Target  : DIED (1 = pasien meninggal, 0 = tidak)  -> kelas minoritas hanya ~6,8%
Sumber  : https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html

Alur:
  1. Membaca data Excel
  2. Pra-pemrosesan (satuan umur & berat, kode 'Unknown' -> missing, kategori jarang digabung)
  3. Eksplorasi missing values
  4. Imputasi missing values: perbandingan Mean, Median, dan MICE (IterativeImputer) pada umur & berat
  5. Pembagian data latih/uji (stratified) + imputasi final (fit di data latih saja)
  6. Penanganan data tidak seimbang: (a) tanpa penanganan, (b) SMOTE, (c) Tomek Links
  7. Pemodelan Regresi Logistik & evaluasi di data uji (recall, precision, F1, ROC-AUC, PR-AUC)

Kebutuhan pustaka: pip install pandas numpy scikit-learn imbalanced-learn matplotlib openpyxl python-calamine
Cara menjalankan : simpan file Excel di folder yang sama dengan file ini, lalu: python tugas_faers_imputasi_smote_tomek.py
"""

# =====================================================================================
# 0. IMPORT PUSTAKA & PENGATURAN
# =====================================================================================
import time
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                         # simpan grafik ke file (tanpa membuka jendela)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import TomekLinks
from sklearn.experimental import enable_iterative_imputer  # noqa: F401  (wajib sebelum IterativeImputer)
from sklearn.impute import IterativeImputer, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, classification_report, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")
pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 30)
SEED = 42
FOLDER = Path(__file__).resolve().parent
FILE_EXCEL = FOLDER / "FAERS_Q4_2025_Adverse_Event_Reports.xlsx"
OUT = FOLDER / "output"
OUT.mkdir(exist_ok=True)
mulai = time.time()


def judul(teks):
    print("\n" + "=" * 90 + f"\n{teks}\n" + "=" * 90)


# =====================================================================================
# 1. MEMBACA DATA
# =====================================================================================
judul("1. MEMBACA DATA")
try:
    df = pd.read_excel(FILE_EXCEL, sheet_name="data", engine="calamine")   # cepat (~40 detik)
except ImportError:
    df = pd.read_excel(FILE_EXCEL, sheet_name="data")                      # cadangan: openpyxl (lebih lambat)
print("Ukuran data (baris, kolom):", df.shape)
print(df.head())

# =====================================================================================
# 2. PRA-PEMROSESAN
# =====================================================================================
judul("2. PRA-PEMROSESAN")
# 2a. Umur -> tahun (FAERS mencatat umur dengan satuan berbeda di kolom age_cod)
faktor_umur = {"YR": 1, "DEC": 10, "MON": 1 / 12, "WK": 1 / 52.1775, "DY": 1 / 365.25, "HR": 1 / 8766}
df["age_years"] = df["age"] * df["age_cod"].map(faktor_umur)
df.loc[(df["age_years"] < 0) | (df["age_years"] > 120), "age_years"] = np.nan     # nilai mustahil -> missing

# 2b. Berat -> kilogram
df["wt_kg"] = np.where(df["wt_cod"] == "LBS", df["wt"] * 0.453592, df["wt"])
df.loc[(df["wt_kg"] <= 0) | (df["wt_kg"] > 300), "wt_kg"] = np.nan                  # nilai mustahil -> missing

# 2c. Cara pemberian obat: 'Unknown' = informasi tidak ada -> missing; jenis intravena digabung
rute = df["ps_route"].replace({"Unknown": np.nan})
rute = rute.where(~rute.fillna("").str.startswith("Intravenous"), "Intravenous")
top_rute = rute.value_counts().head(6).index
df["route"] = rute.where(rute.isin(top_rute) | rute.isna(), "Other")

# 2d. Kategori dengan terlalu banyak nilai -> ambil yang paling sering, sisanya 'Other'
top_obat = df["ps_active_ingredient"].value_counts().head(20).index
df["drug"] = df["ps_active_ingredient"].where(df["ps_active_ingredient"].isin(top_obat), "Other")
top_negara = df["occr_country"].value_counts().head(10).index
df["country"] = df["occr_country"].where(df["occr_country"].isin(top_negara) | df["occr_country"].isna(), "Other")

NUM = ["age_years", "wt_kg", "n_drugs", "n_suspect_drugs", "n_reactions"]
CAT = ["sex", "occp_cod", "i_f_code", "route", "country", "drug"]
TARGET = "DIED"
# Catatan: kolom outcome lain (rawat inap, mengancam nyawa, dll.) TIDAK dipakai karena dicatat bersamaan dengan
# kematian (kebocoran informasi). Kolom tanggal & ID juga tidak dipakai.
data = df[NUM + CAT + [TARGET]].copy()
print("Variabel numerik  :", NUM)
print("Variabel kategorik:", CAT)
print("Ukuran data analisis:", data.shape)
print("\nRingkasan umur (tahun) & berat (kg) setelah konversi:")
print(data[["age_years", "wt_kg"]].describe().round(2))

# =====================================================================================
# 3. EKSPLORASI MISSING VALUES
# =====================================================================================
judul("3. EKSPLORASI MISSING VALUES")
miss = pd.DataFrame({"jumlah_missing": data.isna().sum(), "persen_missing": (data.isna().mean() * 100).round(2)})
miss = miss.sort_values("persen_missing", ascending=False)
print(miss)
miss.to_csv(OUT / "01_tabel_missing.csv")

fig, ax = plt.subplots(figsize=(8, 4.5))
m = miss[miss.persen_missing > 0]
ax.barh(m.index[::-1], m.persen_missing[::-1], color="#4a7ebb")
for i, v in enumerate(m.persen_missing[::-1]):
    ax.text(v + 0.5, i, f"{v:.1f}%", va="center", fontsize=9)
ax.set_xlabel("Persentase missing (%)")
ax.set_title("Persentase Missing Values per Variabel (FAERS Q4 2025)")
ax.set_xlim(0, 100)
plt.tight_layout()
plt.savefig(OUT / "01_grafik_missing.png", dpi=150)
plt.close()

print("\nProporsi pasien meninggal menurut status missing umur (apakah missing terjadi acak?):")
print(data.groupby(data["age_years"].isna())[TARGET].mean().rename({False: "umur tercatat", True: "umur missing"}).round(4))

# =====================================================================================
# 4. IMPUTASI MISSING VALUES: PERBANDINGAN METODE (umur & berat)
# =====================================================================================
judul("4. IMPUTASI MISSING VALUES: PERBANDINGAN MEAN, MEDIAN, DAN MICE")
# Cara menilai ketepatan imputasi: ambil baris yang umur & beratnya LENGKAP, sembunyikan 20% nilainya secara acak,
# isi dengan tiap metode, lalu bandingkan dengan nilai aslinya (RMSE & MAE; makin kecil makin baik).
rng = np.random.default_rng(SEED)
lengkap = data.dropna(subset=["age_years", "wt_kg"]).sample(n=20000, random_state=SEED)
uji = lengkap[NUM].copy()
hasil_imp = []
for kol in ["age_years", "wt_kg"]:
    topeng = rng.random(len(uji)) < 0.20
    asli = uji.loc[topeng, kol].to_numpy()
    X_masked = uji.copy()
    X_masked.loc[topeng, kol] = np.nan
    metode = {
        "Mean": SimpleImputer(strategy="mean"),
        "Median": SimpleImputer(strategy="median"),
        "MICE (IterativeImputer)": IterativeImputer(max_iter=10, random_state=SEED,
                                                    min_value=uji.min().to_numpy(), max_value=uji.max().to_numpy()),
    }
    for nama, imp in metode.items():
        isi = pd.DataFrame(imp.fit_transform(X_masked), columns=NUM, index=X_masked.index).loc[topeng, kol].to_numpy()
        hasil_imp.append({"variabel": kol, "metode": nama, "RMSE": np.sqrt(np.mean((isi - asli) ** 2)),
                          "MAE": np.mean(np.abs(isi - asli))})
hasil_imp = pd.DataFrame(hasil_imp).round(3)
print(hasil_imp.to_string(index=False))
hasil_imp.to_csv(OUT / "02_perbandingan_imputasi.csv", index=False)
terbaik = hasil_imp.loc[hasil_imp.groupby("variabel").RMSE.idxmin(), ["variabel", "metode"]]
print("\nMetode dengan RMSE terkecil per variabel:")
print(terbaik.to_string(index=False))

# =====================================================================================
# 5. PEMBAGIAN DATA & IMPUTASI FINAL (fit HANYA di data latih -> tidak bocor ke data uji)
# =====================================================================================
judul("5. PEMBAGIAN DATA LATIH/UJI & IMPUTASI FINAL")
X, y = data[NUM + CAT], data[TARGET].astype(int)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, stratify=y, random_state=SEED)
print(f"Data latih: {len(X_train):,} baris | Data uji: {len(X_test):,} baris")
print("Proporsi DIED = 1 di latih:", round(y_train.mean(), 4), "| di uji:", round(y_test.mean(), 4))

# numerik: MICE; hasil imputasi dibatasi di antara nilai terkecil & terbesar data latih (mencegah umur > 120 dsb.)
imp_num = IterativeImputer(max_iter=10, random_state=SEED,
                           min_value=X_train[NUM].min().to_numpy(), max_value=X_train[NUM].max().to_numpy())
imp_cat = SimpleImputer(strategy="most_frequent")                   # kategorik: modus (nilai paling sering)
Xtr_num = pd.DataFrame(imp_num.fit_transform(X_train[NUM]), columns=NUM, index=X_train.index)
Xte_num = pd.DataFrame(imp_num.transform(X_test[NUM]), columns=NUM, index=X_test.index)
Xtr_cat = pd.DataFrame(imp_cat.fit_transform(X_train[CAT]), columns=CAT, index=X_train.index)
Xte_cat = pd.DataFrame(imp_cat.transform(X_test[CAT]), columns=CAT, index=X_test.index)
print("Missing setelah imputasi -> latih:", int(Xtr_num.isna().sum().sum() + Xtr_cat.isna().sum().sum()),
      "| uji:", int(Xte_num.isna().sum().sum() + Xte_cat.isna().sum().sum()))

print("\nRata-rata umur & berat sebelum vs sesudah imputasi (data latih):")
print(pd.DataFrame({"sebelum (tanpa missing)": X_train[["age_years", "wt_kg"]].mean(),
                    "sesudah imputasi MICE": Xtr_num[["age_years", "wt_kg"]].mean()}).round(2))

fig, axs = plt.subplots(1, 2, figsize=(11, 4))
for ax, kol, sat in zip(axs, ["age_years", "wt_kg"], ["tahun", "kg"]):
    ax.hist(X_train[kol].dropna(), bins=60, alpha=0.6, density=True, label="data asli (tanpa missing)", color="#4a7ebb")
    ax.hist(Xtr_num.loc[X_train[kol].isna(), kol], bins=60, alpha=0.6, density=True, label="nilai hasil imputasi", color="#d62728")
    ax.set_title(f"Distribusi {kol} ({sat})")
    ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig(OUT / "03_distribusi_sebelum_sesudah_imputasi.png", dpi=150)
plt.close()

# One-hot encoding (kategori -> kolom 0/1) & standardisasi (penting untuk SMOTE/Tomek yang memakai jarak)
enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
sc = StandardScaler()
Xtr = np.hstack([sc.fit_transform(Xtr_num), enc.fit_transform(Xtr_cat)])
Xte = np.hstack([sc.transform(Xte_num), enc.transform(Xte_cat)])
print("Jumlah fitur setelah one-hot encoding:", Xtr.shape[1])

# =====================================================================================
# 6. PENANGANAN DATA TIDAK SEIMBANG: SMOTE & TOMEK LINKS (hanya pada DATA LATIH)
# =====================================================================================
judul("6. PENANGANAN DATA TIDAK SEIMBANG")
skenario = {"Tanpa penanganan": (Xtr, y_train.to_numpy())}

t = time.time()
X_smote, y_smote = SMOTE(random_state=SEED, k_neighbors=5).fit_resample(Xtr, y_train)
skenario["SMOTE"] = (X_smote, y_smote)
print(f"SMOTE selesai ({time.time() - t:.0f} detik)")

t = time.time()
X_tomek, y_tomek = TomekLinks(n_jobs=-1).fit_resample(Xtr, y_train)
skenario["Tomek Links"] = (X_tomek, y_tomek)
print(f"Tomek Links selesai ({time.time() - t:.0f} detik)")

dist = pd.DataFrame({k: pd.Series(v[1]).value_counts().sort_index() for k, v in skenario.items()}).T
dist.columns = ["Tidak meninggal (0)", "Meninggal (1)"]
dist["Total"] = dist.sum(axis=1)
dist["% Meninggal"] = (dist["Meninggal (1)"] / dist["Total"] * 100).round(2)
print("\nDistribusi kelas data latih per skenario:")
print(dist)
dist.to_csv(OUT / "04_distribusi_kelas.csv")
print("\nTomek Links menghapus", int(dist.loc["Tanpa penanganan", "Total"] - dist.loc["Tomek Links", "Total"]),
      "baris kelas mayoritas yang berpasangan (Tomek link) dengan kelas minoritas.")
print("SMOTE menambah", int(dist.loc["SMOTE", "Meninggal (1)"] - dist.loc["Tanpa penanganan", "Meninggal (1)"]),
      "baris sintetis kelas minoritas.")

fig, ax = plt.subplots(figsize=(8, 4.5))
xx = np.arange(len(dist))
ax.bar(xx - 0.2, dist["Tidak meninggal (0)"], 0.4, label="Tidak meninggal (0)", color="#4a7ebb")
ax.bar(xx + 0.2, dist["Meninggal (1)"], 0.4, label="Meninggal (1)", color="#d62728")
for i, (a, b) in enumerate(zip(dist["Tidak meninggal (0)"], dist["Meninggal (1)"])):
    ax.text(i - 0.2, a, f"{a:,}".replace(",", "."), ha="center", va="bottom", fontsize=8)
    ax.text(i + 0.2, b, f"{b:,}".replace(",", "."), ha="center", va="bottom", fontsize=8)
ax.set_xticks(xx)
ax.set_xticklabels(dist.index)
ax.set_ylabel("Jumlah baris data latih")
ax.set_title("Distribusi Kelas Sebelum dan Sesudah SMOTE / Tomek Links")
ax.legend()
plt.tight_layout()
plt.savefig(OUT / "05_distribusi_kelas.png", dpi=150)
plt.close()

# =====================================================================================
# 7. PEMODELAN & EVALUASI DI DATA UJI (data uji TIDAK di-resample)
# =====================================================================================
judul("7. PEMODELAN REGRESI LOGISTIK & EVALUASI")
hasil, prob = [], {}
for nama, (Xs, ys) in skenario.items():
    model = LogisticRegression(max_iter=2000, random_state=SEED)
    model.fit(Xs, ys)
    p = model.predict_proba(Xte)[:, 1]
    pred = (p >= 0.5).astype(int)
    prob[nama] = p
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    hasil.append({"Skenario": nama, "Recall": recall_score(y_test, pred), "Precision": precision_score(y_test, pred, zero_division=0),
                  "F1": f1_score(y_test, pred), "ROC-AUC": roc_auc_score(y_test, p), "PR-AUC": average_precision_score(y_test, p),
                  "TP": tp, "FN": fn, "FP": fp, "TN": tn})
    print(f"\n--- {nama} ---")
    print("Confusion matrix [[TN FP] [FN TP]]:\n", confusion_matrix(y_test, pred))
    print(classification_report(y_test, pred, target_names=["Tidak meninggal", "Meninggal"], digits=3, zero_division=0))
hasil = pd.DataFrame(hasil).set_index("Skenario")
print("\nRINGKASAN EVALUASI (data uji):")
print(hasil.round(3))
hasil.round(4).to_csv(OUT / "06_hasil_evaluasi.csv")

fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
for nama, p in prob.items():
    fpr, tpr, _ = roc_curve(y_test, p)
    pr, rc, _ = precision_recall_curve(y_test, p)
    axs[0].plot(fpr, tpr, label=f"{nama} (AUC {roc_auc_score(y_test, p):.3f})")
    axs[1].plot(rc, pr, label=f"{nama} (AP {average_precision_score(y_test, p):.3f})")
axs[0].plot([0, 1], [0, 1], "k--", lw=0.8)
axs[0].set(xlabel="False Positive Rate", ylabel="True Positive Rate (Recall)", title="Kurva ROC")
axs[1].axhline(y_test.mean(), color="k", ls="--", lw=0.8, label=f"acak ({y_test.mean():.3f})")
axs[1].set(xlabel="Recall", ylabel="Precision", title="Kurva Precision-Recall")
for ax in axs:
    ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig(OUT / "07_kurva_roc_pr.png", dpi=150)
plt.close()

judul("SELESAI")
print(f"Waktu total: {(time.time() - mulai) / 60:.1f} menit. Semua tabel & grafik tersimpan di folder: {OUT}")

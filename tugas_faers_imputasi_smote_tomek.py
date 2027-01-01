# Imputasi missing values dan penanganan data tidak seimbang (SMOTE dan Tomek Links)
# Data: FDA Adverse Event Reporting System (FAERS) Q4 2025

# %% 0. Import pustaka dan pengaturan
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import TomekLinks
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import IterativeImputer, SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")
pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 30)
SEED = 42
NAMA_FILE = "FAERS_Q4_2025_Adverse_Event_Reports.xlsx"
try:
    FOLDER = Path(__file__).resolve().parent
except NameError:
    FOLDER = Path.cwd()
    if not (FOLDER / NAMA_FILE).exists():
        FOLDER = Path.home() / "Downloads" / "TUGAS MANDIRI - FAERS Q4 2025"
FILE_EXCEL = FOLDER / NAMA_FILE
OUT = FOLDER / "output"
OUT.mkdir(exist_ok=True)
print("Folder kerja:", FOLDER)

# %% 1. Membaca data
try:
    df = pd.read_excel(FILE_EXCEL, sheet_name="data", engine="calamine")
except ImportError:
    df = pd.read_excel(FILE_EXCEL, sheet_name="data")
print("Ukuran data (baris, kolom):", df.shape)
print(df.head())

# %% 2. Pra-pemrosesan
faktor_umur = {"YR": 1, "DEC": 10, "MON": 1 / 12, "WK": 1 / 52.1775, "DY": 1 / 365.25, "HR": 1 / 8766}
df["age_years"] = df["age"] * df["age_cod"].map(faktor_umur)
df.loc[(df["age_years"] < 0) | (df["age_years"] > 120), "age_years"] = np.nan

df["wt_kg"] = np.where(df["wt_cod"] == "LBS", df["wt"] * 0.453592, df["wt"])
df.loc[(df["wt_kg"] <= 0) | (df["wt_kg"] > 300), "wt_kg"] = np.nan

rute = df["ps_route"].replace({"Unknown": np.nan})
rute = rute.where(~rute.fillna("").str.startswith("Intravenous"), "Intravenous")
top_rute = rute.value_counts().head(6).index
df["route"] = rute.where(rute.isin(top_rute) | rute.isna(), "Other")

top_obat = df["ps_active_ingredient"].value_counts().head(20).index
df["drug"] = df["ps_active_ingredient"].where(df["ps_active_ingredient"].isin(top_obat), "Other")
top_negara = df["occr_country"].value_counts().head(10).index
df["country"] = df["occr_country"].where(df["occr_country"].isin(top_negara) | df["occr_country"].isna(), "Other")

NUM = ["age_years", "wt_kg", "n_drugs", "n_suspect_drugs", "n_reactions"]
CAT = ["sex", "occp_cod", "i_f_code", "route", "country", "drug"]
TARGET = "DIED"
data = df[NUM + CAT + [TARGET]].copy()
print("Variabel numerik  :", NUM)
print("Variabel kategorik:", CAT)
print("Ukuran data:", data.shape)
print(data[["age_years", "wt_kg"]].describe().round(2))

# %% 3. Missing values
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
ax.set_title("Persentase Missing Values per Variabel")
ax.set_xlim(0, 100)
plt.tight_layout()
plt.savefig(OUT / "01_grafik_missing.png", dpi=150)
plt.show()

# %% 4. Imputasi missing values
# numerik: MICE (IterativeImputer), kategorik: modus
imp_num = IterativeImputer(max_iter=10, random_state=SEED,
                           min_value=data[NUM].min().to_numpy(), max_value=data[NUM].max().to_numpy())
imp_cat = SimpleImputer(strategy="most_frequent")
data_imp = data.copy()
data_imp[NUM] = imp_num.fit_transform(data[NUM])
data_imp[CAT] = imp_cat.fit_transform(data[CAT])

print("Jumlah missing sebelum imputasi:", int(data.isna().sum().sum()))
print("Jumlah missing sesudah imputasi:", int(data_imp.isna().sum().sum()))
print("\nRata-rata sebelum dan sesudah imputasi:")
print(pd.DataFrame({"sebelum": data[["age_years", "wt_kg"]].mean(), "sesudah": data_imp[["age_years", "wt_kg"]].mean()}).round(2))
print("\nJenis kelamin sebelum dan sesudah imputasi:")
print(pd.DataFrame({"sebelum": data["sex"].value_counts(dropna=False), "sesudah": data_imp["sex"].value_counts()}))
data_imp.to_csv(OUT / "02_data_hasil_imputasi.csv", index=False)

fig, axs = plt.subplots(1, 2, figsize=(11, 4))
for ax, kol, sat in zip(axs, ["age_years", "wt_kg"], ["tahun", "kg"]):
    ax.hist(data[kol].dropna(), bins=60, alpha=0.6, density=True, label="data asli (tanpa missing)", color="#4a7ebb")
    ax.hist(data_imp.loc[data[kol].isna(), kol], bins=60, alpha=0.6, density=True, label="nilai hasil imputasi", color="#d62728")
    ax.set_title(f"Distribusi {kol} ({sat})")
    ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig(OUT / "03_distribusi_sebelum_sesudah_imputasi.png", dpi=150)
plt.show()

# %% 5. Persiapan sebelum SMOTE dan Tomek Links
# kategori diubah jadi angka 0/1 dan semua variabel distandarkan karena kedua metode memakai jarak
enc = OneHotEncoder(sparse_output=False)
sc = StandardScaler()
X = np.hstack([sc.fit_transform(data_imp[NUM]), enc.fit_transform(data_imp[CAT])])
y = data_imp[TARGET].astype(int).to_numpy()
print("Ukuran X:", X.shape)
print("\nDistribusi kelas sebelum penanganan:")
awal = pd.Series(y).value_counts().sort_index()
print(pd.DataFrame({"jumlah": awal, "persen": (awal / len(y) * 100).round(2)}, index=[0, 1]).rename(
    index={0: "Tidak meninggal (0)", 1: "Meninggal (1)"}))

# %% 6. SMOTE
X_smote, y_smote = SMOTE(random_state=SEED, k_neighbors=5).fit_resample(X, y)
hasil_smote = pd.Series(y_smote).value_counts().sort_index()
print("Distribusi kelas setelah SMOTE:")
print(pd.DataFrame({"jumlah": hasil_smote, "persen": (hasil_smote / len(y_smote) * 100).round(2)}).rename(
    index={0: "Tidak meninggal (0)", 1: "Meninggal (1)"}))
print("\nData sintetis yang ditambahkan:", len(y_smote) - len(y))

# %% 7. Tomek Links
X_tomek, y_tomek = TomekLinks(n_jobs=-1).fit_resample(X, y)
hasil_tomek = pd.Series(y_tomek).value_counts().sort_index()
print("Distribusi kelas setelah Tomek Links:")
print(pd.DataFrame({"jumlah": hasil_tomek, "persen": (hasil_tomek / len(y_tomek) * 100).round(2)}).rename(
    index={0: "Tidak meninggal (0)", 1: "Meninggal (1)"}))
print("\nData yang dihapus:", len(y) - len(y_tomek))

# %% 8. Perbandingan distribusi kelas
dist = pd.DataFrame({"Sebelum": awal, "SMOTE": hasil_smote, "Tomek Links": hasil_tomek}).T
dist.columns = ["Tidak meninggal (0)", "Meninggal (1)"]
dist["Total"] = dist.sum(axis=1)
dist["% Meninggal"] = (dist["Meninggal (1)"] / dist["Total"] * 100).round(2)
print(dist)
dist.to_csv(OUT / "04_distribusi_kelas.csv")

fig, ax = plt.subplots(figsize=(8, 4.5))
xx = np.arange(len(dist))
ax.bar(xx - 0.2, dist["Tidak meninggal (0)"], 0.4, label="Tidak meninggal (0)", color="#4a7ebb")
ax.bar(xx + 0.2, dist["Meninggal (1)"], 0.4, label="Meninggal (1)", color="#d62728")
for i, (a, b) in enumerate(zip(dist["Tidak meninggal (0)"], dist["Meninggal (1)"])):
    ax.text(i - 0.2, a, f"{a:,}".replace(",", "."), ha="center", va="bottom", fontsize=8)
    ax.text(i + 0.2, b, f"{b:,}".replace(",", "."), ha="center", va="bottom", fontsize=8)
ax.set_xticks(xx)
ax.set_xticklabels(dist.index)
ax.set_ylabel("Jumlah data")
ax.set_title("Distribusi Kelas Sebelum dan Sesudah SMOTE / Tomek Links")
ax.legend()
plt.tight_layout()
plt.savefig(OUT / "05_distribusi_kelas.png", dpi=150)
plt.show()

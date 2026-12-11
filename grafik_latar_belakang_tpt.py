"""
4 GRAFIK LATAR BELAKANG: Tingkat Pengangguran Terbuka (TPT), Sakernas AGUSTUS, API resmi BPS.
  1. Bar   : rata-rata TPT 2020-2026 per provinsi -> provinsi TERTINGGI disorot (Jawa Barat)
  2. Line  : TPT provinsi terpilih per tahun 2020-2026 vs Indonesia
  3. Line  : TPT kab/kota terpilih 2018-2025 vs rentang target RPJMN (belum pernah tercapai)
  4. Bar   : kab/kota terpilih vs 5 kab/kota TPT tertinggi lain di provinsi itu (2025)
Data: data/bps_tpt_prov.parquet (var 543) & data/bps_tpt_kab.parquet (var 2824, kab/kota s/d 2025).
Target RPJMN: 2020-2024 = 3,6-4,3% (Perpres 18/2020); 2025-2029 = 4,0-5,0% (Perpres 12/2025) -> CEK ULANG di dokumen resmi sebelum dikutip.
Hasil: Downloads/Grafik_Latar_Belakang_TPT/ (PNG 300 dpi + data_grafik.xlsx)
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

SOROT, ABU, ABU_TUA, TEKS, TEKS2 = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666"
OUT = Path.home() / "Downloads" / "Grafik_Latar_Belakang_TPT"
OUT.mkdir(parents=True, exist_ok=True)
PROV, KAB = "JAWA BARAT", "Bekasi"
SUMBER = "Sumber: BPS, Survei Angkatan Kerja Nasional (Sakernas) Agustus, diolah."
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
pct = FuncFormatter(lambda x, _: f"{koma(x, 0)}%")

p = pd.read_parquet("data/bps_tpt_prov.parquet")
p = p[p["periode"] == "Agustus"]
lp = p.pivot_table(index="wilayah", columns="tahun", values="nilai")
k = pd.read_parquet("data/bps_tpt_kab.parquet")
k = k[(k["turvar"] == "Jumlah") & k["kode"].str.startswith("32") & ~k["wilayah"].str.contains("JAWA BARAT")]
lk = k.pivot_table(index="wilayah", columns="tahun", values="nilai")


def nama(w):
    w = w.title().replace("Dki", "DKI").replace("Di ", "DI ").replace("Kep. ", "Kep. ")
    return w


def simpan(fig, f):
    fig.savefig(OUT / f, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------- Grafik 1: bar rata-rata 2020-2026 ----------
th1 = list(range(2020, 2027))
g1 = lp[th1].copy()
g1["rata"] = g1.mean(axis=1)
g1["n"] = g1[th1].notna().sum(axis=1)
nas1 = g1.loc["INDONESIA", "rata"]
g1 = g1.drop(index="INDONESIA").sort_values("rata")
lab = [nama(w) + ("*" if n < len(th1) else "") for w, n in zip(g1.index, g1["n"])]
fig, ax = plt.subplots(figsize=(7.5, 9.5))
fig.subplots_adjust(bottom=0.13)
warna = [SOROT if w == PROV else ABU for w in g1.index]
ax.barh(lab, g1["rata"], color=warna, height=0.72, edgecolor="white", linewidth=1)
ax.axvline(nas1, color=ABU_TUA, ls="--", lw=1.2)
ax.text(nas1 + 0.08, len(g1) - 0.3, f"Indonesia {koma(nas1)}%", color=TEKS2, fontsize=9, va="bottom")
for i, (w, v) in enumerate(zip(g1.index, g1["rata"])):
    ax.text(v + 0.06, i, koma(v) + "%", va="center", fontsize=7.5, color=TEKS if w == PROV else TEKS2,
            fontweight="bold" if w == PROV else "normal")
ax.xaxis.set_major_formatter(pct)
ax.set_xlabel("Rata-rata TPT Agustus 2020–2026")
ax.tick_params(axis="y", labelsize=8)
ax.set_title("Rata-rata Tingkat Pengangguran Terbuka per Provinsi, 2020–2026", loc="left", fontsize=11.5, color=TEKS, pad=12)
ax.set_ylim(-0.8, len(g1) + 0.4)
fig.text(0.01, 0.01, SUMBER + "\n*Provinsi hasil pemekaran 2022: rata-rata 2024–2026 (data sebelumnya belum tersedia).",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_bar_TPT_provinsi.png")

# ---------- Grafik 2: line provinsi terpilih ----------
s_prov, s_nas = lp.loc[PROV, th1], lp.loc["INDONESIA", th1]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(th1, s_nas, color=ABU_TUA, lw=2, ls="--", marker="o", ms=5)
ax.plot(th1, s_prov, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(th1, s_prov):
    ax.annotate(koma(y) + "%", (x, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS)
ax.text(th1[-1] + 0.15, s_prov.iloc[-1], nama(PROV), color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(th1[-1] + 0.15, s_nas.iloc[-1], "Indonesia", color=ABU_TUA, va="center", fontsize=9)
ax.set_xlim(th1[0] - 0.4, th1[-1] + 1.2)
ax.set_ylim(0, max(s_prov.max(), s_nas.max()) * 1.18)
ax.set_xticks(th1)
ax.yaxis.set_major_formatter(pct)
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("TPT (%)")
ax.set_title(f"Tingkat Pengangguran Terbuka {nama(PROV)} dan Indonesia, 2020–2026", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_TPT_provinsi_per_tahun.png")

# ---------- Grafik 3: line kab/kota terpilih vs target RPJMN ----------
th3 = list(range(2018, 2026))
s_kab, s_p3 = lk.loc[KAB, th3], lp.loc[PROV, th3]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between([2019.5, 2024.5], 3.6, 4.3, color="#e3e3e3", lw=0)
ax.fill_between([2024.5, 2025.5], 4.0, 5.0, color="#e3e3e3", lw=0)
ax.text(2022, 3.95, "Target RPJMN 2020–2024: 3,6–4,3%", ha="center", va="center", fontsize=8.5, color=TEKS)
ax.text(2025, 3.85, "Target RPJMN\n2025–2029:\n4,0–5,0%", ha="center", va="top", fontsize=7.5, color=TEKS)
ax.plot(th3, s_p3, color=ABU_TUA, lw=2, ls="--", marker="o", ms=5)
ax.plot(th3, s_kab, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y, yp in zip(th3, s_kab, s_p3):
    ax.annotate(koma(y) + "%", (x, y), textcoords="offset points", xytext=(0, 9 if y - yp > 0.6 or x != 2019 else 9),
                ha="center", fontsize=8.5, color=TEKS, bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.text(th3[-1] + 0.15, s_kab.iloc[-1], f"Kab. {KAB}", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(th3[-1] + 0.15, s_p3.iloc[-1] - 0.3, nama(PROV), color=ABU_TUA, va="center", fontsize=9)
ax.set_xlim(th3[0] - 0.4, th3[-1] + 1.3)
ax.set_ylim(0, s_kab.max() * 1.18)
ax.set_xticks(th3)
ax.yaxis.set_major_formatter(pct)
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("TPT (%)")
ax.set_title(f"TPT Kabupaten {KAB} dibandingkan Target RPJMN, 2018–2025", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + "\nTarget: RPJMN 2020–2024 (Perpres 18/2020) & RPJMN 2025–2029 (Perpres 12/2025), target nasional sebagai acuan.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_TPT_kabkota_vs_target_RPJMN.png")

# ---------- Grafik 4: bar kab/kota terpilih vs 5 lainnya ----------
g4 = lk[2025].sort_values(ascending=False).head(6)
lab4 = [("Kota\n" + w[5:]) if w.startswith("Kota ") else f"Kab.\n{w}" for w in g4.index]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.bar(lab4, g4.values, color=[SOROT if w == KAB else ABU for w in g4.index], width=0.62, edgecolor="white", linewidth=1)
for i, (w, v) in enumerate(g4.items()):
    ax.text(i, v + 0.12, koma(v) + "%", ha="center", fontsize=9, color=TEKS, fontweight="bold" if w == KAB else "normal")
ax.axhline(lp.loc[PROV, 2025], color=ABU_TUA, ls="--", lw=1.2)
ax.set_xlim(-0.6, 6.5)
ax.text(6.45, lp.loc[PROV, 2025] + 0.12, f"{nama(PROV)}\n{koma(lp.loc[PROV, 2025])}%", ha="right", va="bottom", fontsize=8.5, color=TEKS2)
ax.yaxis.set_major_formatter(pct)
ax.set_ylim(0, g4.max() * 1.15)
ax.tick_params(axis="x", labelsize=9)
ax.set_ylabel("TPT Agustus 2025 (%)")
ax.set_title(f"Enam Kabupaten/Kota dengan TPT Tertinggi di {nama(PROV)}, 2025", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik4_bar_TPT_kabkota_tertinggi.png")

with pd.ExcelWriter(OUT / "data_grafik.xlsx", engine="openpyxl") as w:
    g1.reset_index().rename(columns={"wilayah": "provinsi", "n": "jumlah_tahun"}).sort_values("rata", ascending=False) \
        .to_excel(w, sheet_name="grafik1_provinsi", index=False)
    pd.DataFrame({"tahun": th1, nama(PROV): s_prov.values, "Indonesia": s_nas.values}).to_excel(w, sheet_name="grafik2_tren", index=False)
    pd.DataFrame({"tahun": th3, f"Kab. {KAB}": s_kab.values, nama(PROV): s_p3.values,
                  "target_bawah": [None, None, 3.6, 3.6, 3.6, 3.6, 3.6, 4.0], "target_atas": [None, None, 4.3, 4.3, 4.3, 4.3, 4.3, 5.0]}) \
        .to_excel(w, sheet_name="grafik3_kab_vs_target", index=False)
    lk.sort_values(2025, ascending=False).reset_index().to_excel(w, sheet_name="grafik4_semua_kabkota", index=False)
print(f"💾 {OUT}")

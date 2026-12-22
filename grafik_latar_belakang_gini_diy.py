"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI, tingkat PROVINSI): KETIMPANGAN (GINI RATIO) DI YOGYAKARTA, 2020-2024 (semua grafik rentang sama).
Gini = indikator BURUK (makin tinggi makin timpang) -> masalah = TERTINGGI.
  1. Line : IPM DIY vs Indonesia (pembuka: DIY terlihat bagus, IPM peringkat 2 nasional)
  2. Bar  : per tahun, 5 provinsi Gini TERTINGGI (DIY merah) -> DIY selalu tertinggi
  3. Line : Gini DIY vs Gini Indonesia vs TARGET Gini nasional (RKP tiap tahun)
Data: BPS API var 98 (Gini Ratio Menurut Provinsi dan Daerah, Perkotaan+Perdesaan, Semester 1/Maret) & var 2207 (IPM metode baru, UHH LF SP2020).
Gini Maret dipakai karena September 2023 tidak ada (Susenas September 2023 tidak dilaksanakan) dan Maret = data yang dipakai untuk kab/kota.
JUJUR: Maret 2025 DIY (0,426) DISALIP DKI Jakarta (0,441) -> rentang 2020-2024 (lihat Excel keterangan).
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, "alat_kesra")
sys.path.insert(0, str(Path(__file__).parent))

SOROT, ABU, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
TH = list(range(2020, 2025))
PROV = "DI YOGYAKARTA"
OUT = Path.home() / "Downloads" / "GRAFIK GINI RATIO DIY 2020-2024"
OUT.mkdir(parents=True, exist_ok=True)
# Target rasio Gini NASIONAL per tahun (Rencana Kerja Pemerintah), rentang (bawah, atas)
TARGET = {2020: (0.375, 0.380), 2021: (0.377, 0.379), 2022: (0.376, 0.378), 2023: (0.375, 0.378), 2024: (0.374, 0.377)}
SRC_TARGET = {2020: "RKP 2020 (Perpres 61/2019), dikutip Tempo Juni 2019", 2021: "RKP 2021 (penyesuaian target, dokumen RKP 2021 Bappenas)",
              2022: "RKP 2022 (Perpres 85/2021) Lampiran I, hlm. PDF 53 & 63", 2023: "RKP 2023, Sekretariat Kabinet", 2024: "RKP 2024, Bappenas"}
LINK_GINI = "https://www.bps.go.id/id/statistics-table/2/OTgjMg%3D%3D/gini-ratio-menurut-provinsi-dan-daerah.html"
LINK_IPM = "https://www.bps.go.id/id/statistics-table/2/MjIwNyMy/-metode-baru--indeks-pembangunan-manusia--ipm--menurut-provinsi--umur-harapan-hidup-hasil-long-form-sp2020-.html"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=3: f"{x:.{n}f}".replace(".", ",")
nm = lambda w: w.title().replace("Dki", "DKI").replace("Di ", "DI ").replace("Kep. ", "Kep. ")


def simpan(fig, f):
    fig.savefig(OUT / f, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def tulis(nama, utama, catatan, rincian=None, judul_rincian="rincian"):
    f = OUT / nama
    with pd.ExcelWriter(f, engine="openpyxl") as w:
        utama.to_excel(w, sheet_name="data_grafik", index=False)
        if rincian is not None:
            rincian.to_excel(w, sheet_name=judul_rincian, index=False)
        pd.DataFrame({"keterangan": catatan}).to_excel(w, sheet_name="keterangan", index=False)
    wb = load_workbook(f)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(12, min(110, max(len(str(c.value or "")) for c in col) + 2))
        ws.freeze_panes = "A2"
    wb.save(f)


# ---------- data dari API BPS ----------
from ambil_api_bps import tabel  # noqa: E402

g_all = tabel(98, lambda s: s.startswith("Perkotaan+"), lambda s: s.startswith("Semester 1"), range(2020, 2026))
ipm = tabel(2207, lambda s: True, lambda s: True, range(2020, 2025))
IND = [i for i in g_all.index if i.upper() == "INDONESIA"][0]
gini_ind = g_all.loc[IND, TH]
G = g_all.drop(index=IND)
assert all(G[t].idxmax() == PROV for t in TH), "DIY tidak selalu tertinggi"
print("tertinggi 2025:", G[2025].idxmax(), G[2025].max(), "| DIY 2025:", G.loc[PROV, 2025])
ipm_ind = ipm.loc[[i for i in ipm.index if i.upper() == "INDONESIA"][0], TH]
ipm_p = ipm.drop(index=[i for i in ipm.index if i.upper() == "INDONESIA"])
rank_ipm = ipm_p[TH].rank(ascending=False).loc[PROV].astype(int)
print("peringkat IPM DIY:", rank_ipm.tolist())

# ---------- Grafik 1: IPM DIY vs Indonesia ----------
s1 = ipm_p.loc[PROV, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH, ipm_ind, color=ABU_TUA, lw=2.2, marker="s", ms=6, markeredgecolor="white", markeredgewidth=1.2)
ax.plot(TH, s1, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, s1, ipm_ind):
    ax.annotate(koma(a, 2), (x, a), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
    ax.annotate(koma(b, 2), (x, b), textcoords="offset points", xytext=(0, -16), ha="center", fontsize=8.5, color=TEKS2, fontweight="bold")
ax.text(TH[-1] + 0.25, s1.iloc[-1], "DI Yogyakarta", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.25, ipm_ind.iloc[-1], "Indonesia", color=TEKS2, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3)
ax.set_ylim(70, 85)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("IPM")
ax.set_title(f"Indeks Pembangunan Manusia (IPM) DI Yogyakarta dan Indonesia, 2020–{TH[-1]}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, [Metode Baru] Indeks Pembangunan Manusia (IPM) menurut Provinsi (UHH hasil Long Form SP2020)."
         "\nSumbu tegak dimulai dari 70.", fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_line_IPM_DIY_vs_Indonesia.png")

# ---------- Grafik 2: 5 provinsi Gini tertinggi per tahun ----------
fig, ax = plt.subplots(figsize=(15, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
BAWAH = 0.35
for t in TH:
    top5 = G[t].dropna().sort_values(ascending=False).head(5).sort_values()          # TERTINGGI paling kanan
    awal = x
    for p, v in top5.items():
        ax.bar(x, v - BAWAH, bottom=BAWAH, color=MERAH if p == PROV else BIRU, width=0.55)
        ax.text(x, v + 0.001, koma(v), ha="center", fontsize=8.5 if p == PROV else 6.5, color=TEKS, fontweight="bold" if p == PROV else "normal")
        ticks.append(x)
        labels.append({"DI YOGYAKARTA": "DIY"}.get(p.upper(), p.upper()))
        baris.append({"Tahun": t, "Provinsi": nm(p), "Gini Ratio (Maret)": v})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.72, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.set_ylim(BAWAH, 0.46)
ax.yaxis.set_major_locator(MultipleLocator(0.02))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: koma(v, 2)))
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Gini Ratio")
ax.set_title(f"Lima Provinsi dengan Gini Ratio Tertinggi, 2020–{TH[-1]}", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.48)
fig.text(0.01, 0.01, "Sumber: BPS, Gini Ratio Menurut Provinsi dan Daerah (Perkotaan+Perdesaan), Maret. Merah = DI Yogyakarta (DIY). Sumbu tegak dimulai dari 0,35.",
         fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik2_bar_per_tahun_5_provinsi_Gini_tertinggi.png")

# ---------- Grafik 3: Gini DIY vs Indonesia vs target ----------
s3 = G.loc[PROV, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
bw, ba = [TARGET[t][0] for t in TH], [TARGET[t][1] for t in TH]
ax.fill_between(TH, bw, ba, color="#bbbbbb", alpha=0.45, lw=0)
ax.plot(TH, ba, color=ABU_TUA, lw=2.2, marker="s", ms=5)
for t, a, b in zip(TH, bw, ba):
    ax.text(t, a - 0.004, f"{koma(a)}–{koma(b)}", ha="center", va="top", fontsize=7.2, color=TEKS2)
ax.text(TH[0] - 0.4, 0.355, "Target Gini nasional (RKP tiap tahun)", fontsize=8.5, color=TEKS, va="bottom")
ax.plot(TH, gini_ind, color=TEKS2, lw=1.6, ls="--", marker="o", ms=4)
for t, v in zip(TH, gini_ind):
    ax.annotate(koma(v), (t, v), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7.5, color=TEKS2)
ax.text(TH[-1] + 0.4, gini_ind.iloc[-1] + 0.001, "Indonesia", color=TEKS2, va="center", fontsize=8.5)
ax.plot(TH, s3, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x_, y in zip(TH, s3):
    ax.annotate(koma(y), (x_, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.15, s3.iloc[-1], "DI Yogyakarta", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.4)
ax.set_ylim(0.35, 0.47)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(0.02))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: koma(v, 2)))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Gini Ratio")
ax.set_title(f"Gini Ratio DI Yogyakarta, Indonesia, dan Target Nasional, 2020–{TH[-1]}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, Gini Ratio Menurut Provinsi dan Daerah (Perkotaan+Perdesaan), Maret; target: Rencana Kerja Pemerintah (RKP) 2020–2024."
         "\nSumbu tegak dimulai dari 0,35. Gini 0 = merata sempurna, 1 = timpang sempurna.", fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_Gini_DIY_vs_target.png")

# ---------- Excel ----------
RT = f"2020-{TH[-1]}"
tulis("1_line_IPM_DIY_vs_Indonesia.xlsx", pd.DataFrame({"Tahun": TH, "IPM DI Yogyakarta": s1.values, "IPM Indonesia": ipm_ind.values,
      "Peringkat DIY (dari 38 provinsi)": rank_ipm.values}), [
    f"Grafik 1 (LINE, pembuka): IPM DIY {RT} selalu peringkat 2 nasional (setelah DKI Jakarta) dan jauh di atas Indonesia.",
    "Narasi: 'pembangunan manusia DIY termasuk terbaik di Indonesia, TETAPI kenyataannya ketimpangan pengeluaran DIY selalu yang paling tinggi' -> lanjut grafik 2.",
    "Sumber: BPS, [Metode Baru] Indeks Pembangunan Manusia (IPM) menurut Provinsi (Umur Harapan Hidup Hasil Long Form SP2020).",
    "Link: " + LINK_IPM], ipm_p[TH].round(2).reset_index().rename(columns={"wilayah": "Provinsi"}), "IPM_semua_provinsi")
c2 = [f"Grafik 2 (BAR per tahun): 5 provinsi Gini Ratio TERTINGGI tiap tahun {RT} (Maret), urut naik; DIY merah dan SELALU tertinggi.",
      "Gini Ratio: 0 = pengeluaran merata sempurna, 1 = timpang sempurna. Indikator BURUK: makin tinggi makin timpang.",
      "Dipakai angka MARET karena data September 2023 tidak ada di BPS.",
      f"JUJUR: Maret 2025 DIY ({koma(G.loc[PROV, 2025])}) disalip DKI Jakarta ({koma(G.loc['DKI JAKARTA', 2025])}) -> DIY peringkat 2. Karena itu rentang grafik 2020-2024.",
      "Papua Selatan baru muncul sejak 2024 (provinsi pemekaran).",
      "Sumber: BPS, Gini Ratio Menurut Provinsi dan Daerah, kolom Perkotaan+Perdesaan, Semester 1 (Maret).", "Link: " + LINK_GINI]
tulis("2_bar_per_tahun_5_provinsi_Gini_tertinggi.xlsx", pd.DataFrame(baris), c2,
      g_all.round(3).reset_index().rename(columns={"wilayah": "Provinsi"}), "Gini_Maret_2020-2025")
tulis("3_line_Gini_DIY_vs_target.xlsx", pd.DataFrame({"Tahun": TH, "Gini DI Yogyakarta": s3.values, "Gini Indonesia": gini_ind.values,
      "Target nasional (bawah)": bw, "Target nasional (atas)": ba, "Sumber target": [SRC_TARGET[t] for t in TH]}), [
    f"Grafik 3 (LINE): Gini DIY {RT} SELALU di atas Gini Indonesia dan JAUH di atas target nasional (selisih 0,05-0,07 poin dari batas atas target).",
    "JUJUR soal tren: DIY naik 2020-2023 (puncak 0,449) lalu turun 2024 (0,435) -> tulis 'tetap tinggi / berfluktuasi', BUKAN 'naik terus'.",
    "Target adalah target NASIONAL (bukan khusus DIY), dari Rencana Kerja Pemerintah (RKP) tiap tahun. Target akhir RPJMN 2020-2024 untuk 2024: 0,360-0,374.",
    "Target 2022 dicek langsung di Perpres 85/2021 (RKP 2022) Lampiran I: 'rasio gini turun menjadi 0,376-0,378'. Target tahun lain dari dokumen/rilis Bappenas & Setkab (lihat kolom Sumber target).",
    "Link RKP 2022: https://luk.staff.ugm.ac.id/atur/Perpres85-2021RencanaKerjaPemerintah2022-LampiranI.pdf",
    "Link RKP 2023 (Setkab): https://setkab.go.id/en/govt-unveils-seven-priorities-on-2023-work-plan/",
    "Link RKP 2024 (Bappenas): https://bappenas.go.id/en/berita/kepala-bappenas-paparkan-strategi-capai-sasaran-pembangunan-rkp-2024-JvFvS",
    "Link RKP 2021 (Bappenas): https://simreg.bappenas.go.id/assets/temaalus/document/Publikasi/DokPub/RKP_2021_bidang_pertanahan.pdf",
    "Link target 2020 (Tempo): https://en.tempo.co/amp/1215303/bappenas-positive-upon-reducing-poverty-rate-and-gini-ratio",
    "Sumber Gini: BPS, Gini Ratio Menurut Provinsi dan Daerah (Perkotaan+Perdesaan), Maret. Link: " + LINK_GINI])
print("OK", OUT)
print("Gini DIY:", s3.round(3).tolist(), "| Indonesia:", gini_ind.round(3).tolist())

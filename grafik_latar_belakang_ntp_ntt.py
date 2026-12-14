"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI, tingkat PROVINSI): NTP NELAYAN Nusa Tenggara Timur, 2020-2025 (SEMUA grafik rentang sama).
Indikator BAIK (makin tinggi makin sejahtera) -> masalah = TERENDAH & turun. NTP < 100 = indeks harga dibayar > diterima (merugi).
  1. Bar  : rata-rata NTP Nelayan 2020-2025 per provinsi -> NTT TERENDAH
  2. Line : NTP Nelayan NTT per tahun vs target RPJMN 2020-2024 (NTP 105) & garis impas 100
  3. Bar  : per tahun 2020-2025, 5 provinsi NTP Nelayan TERENDAH (NTT merah = SELALU terendah)
Data: BPS var 1741 'NTP (Nilai Tukar Petani) menurut Provinsi (2018=100)', subsektor 'Nelayan' (bulanan -> rata-rata 12 bulan),
lewat data/olah/panel_bps.parquet (API resmi BPS). Target: RPJMN 2020-2024 NTP 2024 = 105 (evaluasi Bappenas); NTN baseline 103.
Hasil: Downloads/GRAFIK NTP NELAYAN NTT 2020-2025/
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

SOROT, ABU, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
OUT = Path.home() / "Downloads" / "GRAFIK NTP NELAYAN NTT 2020-2025"
OUT.mkdir(parents=True, exist_ok=True)
SUMBER = "Sumber: BPS, Statistik Nilai Tukar Petani (2018=100), subsektor nelayan; rata-rata 12 bulan, diolah."
PROV, TH, TARGET = "NUSA TENGGARA TIMUR", list(range(2020, 2026)), 105
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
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
        pd.DataFrame({"keterangan": catatan + [SUMBER + " API resmi webapi.bps.go.id (var 1741)."]}).to_excel(w, sheet_name="keterangan", index=False)
    wb = load_workbook(f)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(12, min(90, max(len(str(c.value or "")) for c in col) + 2))
            for c in col[1:]:
                if isinstance(c.value, float):
                    c.number_format = "0.00"
        ws.freeze_panes = "A2"
    wb.save(f)


d = pd.read_parquet("data/olah/panel_bps.parquet", columns=["var_id", "wilayah", "kategori", "bulan", "nilai"])
d = d[(d["var_id"] == "1741") & (d["kategori"].str.strip() == "Nelayan") & d["bulan"].dt.year.isin(TH)]
assert (d.groupby(d["bulan"].dt.year)["bulan"].nunique() == 12).all(), "ada tahun yang bulannya tidak lengkap"
w = d.groupby(["wilayah", d["bulan"].dt.year])["nilai"].mean().unstack()
w = w.drop(index=[i for i in w.index if i.upper() == "INDONESIA"], errors="ignore")
assert all(w[t].idxmin() == PROV for t in TH), "NTT tidak selalu terendah"

# ---------- Grafik 1 ----------
g1 = w[TH].copy()
g1["rata"], g1["n"] = g1[TH].mean(axis=1), g1[TH].notna().sum(axis=1)
g1 = g1.dropna(subset=["rata"]).sort_values("rata", ascending=False)       # terendah di ATAS
lab = [nm(x) + ("*" if n < len(TH) else "") for x, n in zip(g1.index, g1["n"])]
fig, ax = plt.subplots(figsize=(7.5, 9.5))
fig.subplots_adjust(bottom=0.12)
ax.barh(lab, g1["rata"], color=[SOROT if x == PROV else ABU for x in g1.index], height=0.72, edgecolor="white", linewidth=1)
for i, (x, v) in enumerate(zip(g1.index, g1["rata"])):
    ax.text(v + 0.4, i, koma(v), va="center", fontsize=7.5, color=TEKS if x == PROV else TEKS2, fontweight="bold" if x == PROV else "normal")
ax.axvline(100, color=ABU_TUA, ls="--", lw=1.2)
ax.text(100.4, len(g1) - 0.3, "100 = impas", color=TEKS2, fontsize=8.5, va="bottom")
ax.set_xlim(80, g1["rata"].max() + 6)
ax.set_ylim(-0.8, len(g1) + 0.4)
ax.set_xlabel("Rata-rata NTP subsektor nelayan 2020–2025 (2018=100)")
ax.tick_params(axis="y", labelsize=8)
ax.set_title("Rata-rata Nilai Tukar Petani Subsektor Nelayan per Provinsi, 2020–2025", loc="left", fontsize=11, color=TEKS, pad=12)
fig.text(0.01, 0.01, SUMBER + "\nSumbu mendatar dimulai dari 80. *Provinsi pemekaran 2022: rata-rata tahun yang tersedia.",
         fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik1_bar_NTP_nelayan_provinsi.png")

# ---------- Grafik 2 ----------
s = w.loc[PROV, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot([2019.6, 2024.4], [TARGET, TARGET], color=ABU_TUA, lw=2.2)
ax.text(2022, TARGET + 0.4, "Target RPJMN 2020–2024: NTP 105", ha="center", va="bottom", fontsize=8.5, color=TEKS)
ax.axhline(100, color=ABU_TUA, ls="--", lw=1)
ax.text(TH[0] - 0.4, 100.4, "100 = impas", fontsize=8, color=TEKS2, va="bottom")
ax.plot(TH, s, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(TH, s):
    ax.annotate(koma(y), (x, y), textcoords="offset points", xytext=(0, -17), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.15, s.iloc[-1] + 1.2, "NTT", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3)
ax.set_ylim(85, 108)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("NTP subsektor nelayan (2018=100)")
ax.set_title("NTP Subsektor Nelayan Nusa Tenggara Timur dan Target RPJMN, 2020–2025", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + "\nSumbu tegak dimulai dari 85. Target: RPJMN 2020–2024 (Perpres 18/2020), NTP 105 pada 2024.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_NTP_nelayan_NTT_vs_target.png")

# ---------- Grafik 3 ----------
fig, ax = plt.subplots(figsize=(15, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
for t in TH:
    bot5 = w[t].dropna().sort_values().head(5).sort_values(ascending=False)   # TERENDAH paling kanan
    awal = x
    for p, v in bot5.items():
        ax.bar(x, v - 80, bottom=80, color=MERAH if p == PROV else BIRU, width=0.55)
        ax.text(x, v + 0.3, koma(v), ha="center", fontsize=8.5 if p == PROV else 6.3, color=TEKS, fontweight="bold" if p == PROV else "normal")
        ticks.append(x)
        labels.append({"NUSA TENGGARA TIMUR": "NTT", "NUSA TENGGARA BARAT": "NTB"}.get(p.upper(), p.upper()))
        baris.append({"Tahun": t, "Provinsi": nm(p), "NTP nelayan": round(v, 2)})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.axhline(100, color=ABU_TUA, ls="--", lw=1)
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.72, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.set_ylim(80, 103)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("NTP subsektor nelayan (2018=100)")
ax.set_title("Lima Provinsi dengan NTP Subsektor Nelayan Terendah, 2020–2025", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.48)
fig.text(0.01, 0.01, SUMBER + " Merah = Nusa Tenggara Timur (NTT). Sumbu tegak dimulai dari 80; garis putus = 100 (impas).",
         fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik3_bar_per_tahun_5_provinsi_NTP_nelayan_terendah.png")

# ---------- Excel ----------
tulis("1_bar_NTP_nelayan_provinsi.xlsx", pd.DataFrame({"Provinsi": lab, "Rata-rata NTP nelayan 2020-2025": g1["rata"].round(2).values}), [
    "Grafik 1 (BAR): rata-rata NTP subsektor nelayan 2020-2025 per provinsi, urut dari TERENDAH. Nusa Tenggara Timur terendah.",
    "NTP = indeks harga yang diterima / indeks harga yang dibayar x 100. Di bawah 100 = biaya hidup & produksi naik lebih cepat dari pendapatan (merugi).",
    "*Provinsi pemekaran 2022: rata-rata tahun yang tersedia."], w[TH].round(2).reset_index().rename(columns={"wilayah": "Provinsi"}), "per_tahun_semua_provinsi")
tulis("2_line_NTP_nelayan_NTT_vs_target.xlsx", pd.DataFrame({"Tahun": TH, "NTP nelayan NTT": s.round(2).values,
                                                             "Target RPJMN 2020-2024": [TARGET] * 5 + [None], "Garis impas": [100] * len(TH)}), [
    "Grafik 2 (LINE): NTP subsektor nelayan NTT 2020-2025: SELALU di bawah 100 dan jauh di bawah target RPJMN (NTP 105).",
    "Tren CENDERUNG TURUN 2020-2024 (94,20 -> 89,49) dengan kenaikan tipis 2023 (+0,87) & 2025 (+2,32) -> tulis 'cenderung menurun', BUKAN 'turun terus'.",
    "Target: RPJMN 2020-2024 NTP 2024 = 105 (evaluasi Bappenas). NTN (nilai tukar nelayan) baseline RPJMN = 103. Target 2025-2029 belum dicek -> 2025 tanpa garis target.",
    "CEK ULANG angka target di dokumen resmi RPJMN sebelum dikutip."])
tulis("3_bar_per_tahun_5_provinsi_NTP_nelayan_terendah.xlsx", pd.DataFrame(baris), [
    "Grafik 3 (BAR per tahun): 5 provinsi NTP subsektor nelayan TERENDAH tiap tahun 2020-2025, urut turun; NTT (merah) SELALU terendah.",
    "Catatan: 2026 (10 bulan) TIDAK dipakai; pada 2026 Papua Barat Daya sempat lebih rendah dari NTT.",
    "JUJUR: pada 2020 NTT hanya TIPIS lebih rendah dari Bengkulu (94,20 vs 94,29); tahun lain selisihnya jelas.",
    "Cara di Excel: blok tabel -> Insert -> Clustered Column; warnai batang NTT merah; atur sumbu tegak mulai 80."])
print(f"💾 {OUT}")
print(s.round(2).to_dict())

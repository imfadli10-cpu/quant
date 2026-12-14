"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI / ketenagakerjaan): TPT Kepulauan Riau -> Kota Batam. Sumber: BPS (Sakernas Agustus).
  1. Bar  : rata-rata TPT 2020-2025 per provinsi (Kepri disorot; peringkat 3 nasional)
  2. Line : TPT Kota Batam 2020-2025 vs target RPJMN (tidak pernah tercapai)
  3. Bar  : per tahun 2020-2025, 5 kab/kota TPT tertinggi di Kepri (Batam merah = SELALU tertinggi)
(grafik tren provinsi dihilangkan atas izin pengguna: TPT Kepri menurun 2020-2025)
Data: data/bps_tpt_prov.parquet (var 543), data/bps_tpt_kab.parquet (var 2824). Target RPJMN 2020-2024 3,6-4,3%; 2025-2029 4,0-5,0% (cek dokumen resmi).
Hasil: Downloads/GRAFIK TPT KEPRI - BATAM 2020-2025/
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

SOROT, ABU, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
OUT = Path.home() / "Downloads" / "GRAFIK TPT KEPRI - BATAM 2020-2025"
OUT.mkdir(parents=True, exist_ok=True)
SUMBER = "Sumber: BPS, Survei Angkatan Kerja Nasional (Sakernas) Agustus, diolah."
PROV, KAB = "KEP. RIAU", "Kota Batam"
T_LAMA, T_BARU = (3.6, 4.3), (4.0, 5.0)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
pct = FuncFormatter(lambda x, _: f"{koma(x, 0)}%")
nm = lambda w: w.title().replace("Dki", "DKI").replace("Di ", "DI ")


def simpan(fig, f):
    fig.savefig(OUT / f, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def tulis(nama, utama, catatan, rincian=None, judul_rincian="rincian"):
    f = OUT / nama
    with pd.ExcelWriter(f, engine="openpyxl") as w:
        utama.to_excel(w, sheet_name="data_grafik", index=False)
        if rincian is not None:
            rincian.to_excel(w, sheet_name=judul_rincian, index=False)
        pd.DataFrame({"keterangan": catatan + [SUMBER + " API resmi webapi.bps.go.id (var 543 & 2824)."]}).to_excel(w, sheet_name="keterangan", index=False)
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


p = pd.read_parquet("data/bps_tpt_prov.parquet").query("periode == 'Agustus'").pivot_table(index="wilayah", columns="tahun", values="nilai")
k = pd.read_parquet("data/bps_tpt_kab.parquet")
k = k[(k["turvar"] == "Jumlah") & k["kode"].str.startswith("21") & ~k["wilayah"].str.contains("<b>|RIAU", regex=True)]
lk = k.pivot_table(index="wilayah", columns="tahun", values="nilai")
TH1 = TH = list(range(2020, 2026))     # SEMUA grafik rentang SAMA
assert all(lk[t].idxmax() == KAB for t in TH), "Batam TIDAK selalu tertinggi"

# ---------- Grafik 1 ----------
g1 = p[TH1].copy()
nas = g1.loc["INDONESIA"].mean()
g1 = g1.drop(index="INDONESIA")
g1["rata"], g1["n"] = g1[TH1].mean(axis=1), g1[TH1].notna().sum(axis=1)
g1 = g1.sort_values("rata")
lab = [nm(w) + ("*" if n < len(TH1) else "") for w, n in zip(g1.index, g1["n"])]
fig, ax = plt.subplots(figsize=(7.5, 9.5))
fig.subplots_adjust(bottom=0.13)
ax.barh(lab, g1["rata"], color=[SOROT if w == PROV else ABU for w in g1.index], height=0.72, edgecolor="white", linewidth=1)
ax.axvline(nas, color=ABU_TUA, ls="--", lw=1.2)
ax.text(nas + 0.08, len(g1) - 0.3, f"Indonesia {koma(nas)}%", color=TEKS2, fontsize=9, va="bottom")
for i, (w, v) in enumerate(zip(g1.index, g1["rata"])):
    ax.text(v + 0.06, i, koma(v) + "%", va="center", fontsize=7.5, color=TEKS if w == PROV else TEKS2, fontweight="bold" if w == PROV else "normal")
ax.xaxis.set_major_formatter(pct)
ax.set_ylim(-0.8, len(g1) + 0.4)
ax.set_xlabel("Rata-rata TPT Agustus 2020–2025")
ax.tick_params(axis="y", labelsize=8)
ax.set_title("Rata-rata Tingkat Pengangguran Terbuka per Provinsi, 2020–2025", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, 0.01, SUMBER + "\n*Provinsi hasil pemekaran 2022: rata-rata 2024–2025.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik1_bar_TPT_provinsi.png")

# ---------- Grafik 2: Batam vs target ----------
s = lk.loc[KAB, TH]
sp = p.loc[PROV, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between([2019.5, 2024.5], *T_LAMA, color="#e3e3e3", lw=0)
ax.fill_between([2024.5, 2025.5], *T_BARU, color="#e3e3e3", lw=0)
ax.text(2022, T_LAMA[0] - 0.3, "Target RPJMN 2020–2024: 3,6–4,3%", ha="center", va="top", fontsize=8.5, color=TEKS)
ax.text(2025, T_BARU[0] - 0.3, "Target RPJMN\n2025–2029:\n4,0–5,0%", ha="center", va="top", fontsize=7.5, color=TEKS)
ax.plot(TH, sp, color=ABU_TUA, lw=1.8, ls="--", marker="o", ms=5)
ax.plot(TH, s, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(TH, s):
    ax.annotate(koma(y) + "%", (x, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.text(TH[-1] + 0.15, s.iloc[-1] + 0.25, KAB, color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.15, sp.iloc[-1] - 0.25, "Kepulauan Riau", color=ABU_TUA, va="center", fontsize=9)
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.4)
ax.set_ylim(0, s.max() * 1.18)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(2))
ax.yaxis.set_major_formatter(pct)
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("TPT (%)")
ax.set_title(f"TPT {KAB} dibandingkan Target RPJMN, 2020–2025", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + "\nTarget: RPJMN 2020–2024 (Perpres 18/2020) & RPJMN 2025–2029 (Perpres 12/2025), target nasional sebagai acuan.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_TPT_KotaBatam_vs_target_RPJMN.png")

# ---------- Grafik 3: bar per tahun ----------
fig, ax = plt.subplots(figsize=(13, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
for t in TH:
    top5 = lk[t].sort_values(ascending=False).head(5).sort_values()
    awal = x
    for w, v in top5.items():
        ax.bar(x, v, color=MERAH if w == KAB else BIRU, width=0.55)
        ax.text(x, v + 0.15, koma(v), ha="center", fontsize=8.5 if w == KAB else 6.8, color=TEKS, fontweight="bold" if w == KAB else "normal")
        ticks.append(x)
        labels.append(w.upper() if w.startswith("Kota") else "KAB. " + w.upper())
        baris.append({"Tahun": t, "Kabupaten/Kota": w if w.startswith("Kota") else f"Kab. {w}", "TPT (%)": round(v, 2)})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.78, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.yaxis.set_major_locator(MultipleLocator(2))
ax.yaxis.set_major_formatter(pct)
ax.set_ylim(0, lk[TH].max().max() * 1.15)
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("TPT (%)")
ax.set_title("Lima Kabupaten/Kota dengan TPT Tertinggi di Kepulauan Riau, 2020–2025", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.5)
fig.text(0.01, 0.01, SUMBER + " Merah = Kota Batam.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik3_bar_per_tahun_5_kabkota_TPT_Kepri.png")

# ---------- Excel ----------
d1 = pd.DataFrame({"Provinsi": lab, "Rata-rata TPT 2020-2025 (%)": g1["rata"].round(2).values, "Indonesia (%)": round(nas, 2)}).iloc[::-1]
tulis("1_bar_TPT_provinsi.xlsx", d1, [
    "Grafik 1 (BAR): rata-rata TPT Agustus 2020-2025 per provinsi. Kepulauan Riau PERINGKAT 3 (8,02%) setelah Jawa Barat (8,26%) & Banten (8,10%).",
    "Tulis di naskah: 'Kepulauan Riau termasuk tiga provinsi dengan TPT tertinggi di Indonesia' (BUKAN 'tertinggi').",
    "*Provinsi pemekaran 2022: rata-rata 2024-2025."], p[TH1].round(2).reset_index(), "per_tahun_semua_provinsi")
tulis("2_line_TPT_KotaBatam_vs_target_RPJMN.xlsx", pd.DataFrame({
    "Tahun": TH, "Kota Batam (%)": s.round(2).values, "Kepulauan Riau (%)": sp.round(2).values,
    "Target RPJMN batas bawah (%)": [T_LAMA[0]] * 5 + [T_BARU[0]], "Target RPJMN batas atas (%)": [T_LAMA[1]] * 5 + [T_BARU[1]]}), [
    "Grafik 2 (LINE): TPT Kota Batam 2020-2025 vs target RPJMN nasional: SELALU di atas batas atas target (11,79% -> 7,57%).",
    "Target RPJMN 2020-2024 = 3,6-4,3% (Perpres 18/2020); RPJMN 2025-2029 = 4,0-5,0% pd 2029 (Perpres 12/2025). CEK ULANG di dokumen resmi.",
    "Data kab/kota baru tersedia s/d 2025."])
tulis("3_bar_per_tahun_5_kabkota_TPT_Kepri.xlsx", pd.DataFrame(baris), [
    "Grafik 3 (BAR per tahun): 5 kab/kota TPT tertinggi di Kepulauan Riau tiap tahun 2020-2025, urut naik; Kota Batam (merah) SELALU tertinggi.",
    "Kepri hanya punya 7 kab/kota -> 5 teratas = hampir semua. Cara di Excel: blok tabel -> Insert -> Clustered Column, warnai Batam merah."],
    lk[TH].round(2).sort_values(2025, ascending=False).reset_index().rename(columns={"wilayah": "Kab/Kota"}), "semua_kabkota_Kepri")
print(f"💾 {OUT}")
print(s.round(2).to_dict())

"""
4 GRAFIK LATAR BELAKANG (indikator ke-2): KEMISKINAN, Susenas MARET, API resmi BPS.
  1. Bar  : rata-rata JUMLAH penduduk miskin 2020-2026 per provinsi -> Jawa Timur tertinggi
  2. Line : jumlah penduduk miskin Jawa Timur per tahun (+ Jabar & Jateng pembanding), 2020-2026
  3. Line : PERSENTASE penduduk miskin Kab. Sampang 2017-2026 vs target RPJMN (tidak pernah tercapai)
  4. Bar  : Sampang vs 5 kab/kota persentase kemiskinan tertinggi lain di Jawa Timur (2026)
Data: var 185 (jumlah, ribu jiwa) & 192 (persen) domain 0000; var 497 domain 3500 (persen kab/kota Jatim). Diunduh 11 Des 2026.
Target RPJMN: 2020-2024 = 6,5-7,0% pd 2024 (Perpres 18/2020); 2025-2029 = 4,5-5,0% pd 2029 (Perpres 12/2025) -> CEK ULANG di dokumen resmi.
Hasil: Downloads/Grafik_Latar_Belakang_Kemiskinan/ (4 PNG 300 dpi + 4 Excel siap grafik)
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

SOROT, ABU, ABU_TUA, TEKS, TEKS2 = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666"
OUT = Path.home() / "Downloads" / "Grafik_Latar_Belakang_Kemiskinan"
OUT.mkdir(parents=True, exist_ok=True)
PROV, KAB, MARET = "JAWA TIMUR", "Sampang", "Semester 1 (Maret)"
SUMBER = "Sumber: BPS, Survei Sosial Ekonomi Nasional (Susenas) Maret, diolah."
T_LAMA, T_BARU = (6.5, 7.0), (4.5, 5.0)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
nm = lambda w: w.title().replace("Dki", "DKI").replace("Di ", "DI ")
kab = lambda w: ("Kota " + w[5:]) if w.startswith("Kota ") else f"Kab. {w}"

pj = pd.read_parquet("data/bps_miskin_prov_jumlah.parquet")
pj = pj[(pj["turvar"] == "Jumlah") & (pj["periode"] == MARET)].pivot_table(index="wilayah", columns="tahun", values="nilai")
pp = pd.read_parquet("data/bps_miskin_prov_persen.parquet")
pp = pp[(pp["turvar"] == "Jumlah") & (pp["periode"] == MARET)].pivot_table(index="wilayah", columns="tahun", values="nilai")
lk = pd.read_parquet("data/bps_miskin_kab_jatim.parquet").pivot_table(index="wilayah", columns="tahun", values="nilai")
lk = lk[~lk.index.str.upper().str.contains("JAWA TIMUR")]
th1, th3 = list(range(2020, 2027)), list(range(2017, 2027))


def simpan(fig, f):
    fig.savefig(OUT / f, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def garis(ax, x, y, warna, tebal, putus=False):
    ax.plot(x, y, color=warna, lw=tebal, ls="--" if putus else "-", marker="o", ms=7 if not putus else 5,
            markeredgecolor="white", markeredgewidth=1.5 if not putus else 0)


# ---------- Grafik 1 ----------
g1 = pj[th1].copy()
g1 = g1.drop(index="INDONESIA")
g1["rata"], g1["n"] = g1[th1].mean(axis=1), g1[th1].notna().sum(axis=1)
g1 = g1.sort_values("rata")
lab = [nm(w) + ("*" if n < len(th1) else "") for w, n in zip(g1.index, g1["n"])]
fig, ax = plt.subplots(figsize=(7.5, 9.5))
fig.subplots_adjust(bottom=0.13)
ax.barh(lab, g1["rata"], color=[SOROT if w == PROV else ABU for w in g1.index], height=0.72, edgecolor="white", linewidth=1)
for i, (w, v) in enumerate(zip(g1.index, g1["rata"])):
    ax.text(v + 30, i, koma(v, 1), va="center", fontsize=7.5, color=TEKS if w == PROV else TEKS2, fontweight="bold" if w == PROV else "normal")
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: koma(x, 0)))
ax.set_xlim(0, g1["rata"].max() * 1.12)
ax.set_ylim(-0.8, len(g1) - 0.2)
ax.set_xlabel("Rata-rata jumlah penduduk miskin Maret 2020–2026 (ribu jiwa)")
ax.tick_params(axis="y", labelsize=8)
ax.set_title("Rata-rata Jumlah Penduduk Miskin per Provinsi, 2020–2026", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, 0.01, SUMBER + "\n*Provinsi hasil pemekaran 2022: rata-rata tahun yang tersedia saja.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik1_bar_jumlah_miskin_provinsi.png")

# ---------- Grafik 2 ----------
fig, ax = plt.subplots(figsize=(7.5, 4.3))
for w, geser in (("JAWA BARAT", 70), ("JAWA TENGAH", -70)):
    garis(ax, th1, pj.loc[w, th1], ABU_TUA, 1.8, putus=True)
    ax.text(th1[-1] + 0.15, pj.loc[w, th1[-1]] + geser, nm(w), color=ABU_TUA, va="center", fontsize=9)
s2 = pj.loc[PROV, th1]
garis(ax, th1, s2, SOROT, 2.4)
for x, y in zip(th1, s2):
    ax.annotate(koma(y, 1), (x, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.text(th1[-1] + 0.15, s2.iloc[-1] + 60, nm(PROV), color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(th1[0] - 0.4, th1[-1] + 1.3)
ax.set_ylim(0, s2.max() * 1.15)
ax.set_xticks(th1)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: koma(x, 0)))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Penduduk miskin (ribu jiwa)")
ax.set_title(f"Jumlah Penduduk Miskin {nm(PROV)}, 2020–2026", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_jumlah_miskin_JawaTimur.png")

# ---------- Grafik 3 ----------
s3, sp = lk.loc[KAB, th3], pp.loc[PROV, th3]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between([2019.5, 2024.5], *T_LAMA, color="#e3e3e3", lw=0)
ax.fill_between([2024.5, 2026.5], *T_BARU, color="#e3e3e3", lw=0)
ax.text(2022, T_LAMA[0] - 0.4, f"Target RPJMN 2020–2024: {koma(T_LAMA[0], 1)}–{koma(T_LAMA[1], 1)}%", ha="center", va="top", fontsize=8.5, color=TEKS)
ax.text(2025.5, T_BARU[0] - 0.4, f"Target RPJMN 2025–2029:\n{koma(T_BARU[0], 1)}–{koma(T_BARU[1], 1)}%", ha="center", va="top", fontsize=7.5, color=TEKS)
garis(ax, th3, sp, ABU_TUA, 1.8, putus=True)
garis(ax, th3, s3, SOROT, 2.4)
for x, y in zip(th3, s3):
    ax.annotate(koma(y) + "%", (x, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8, color=TEKS,
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
ax.text(th3[-1] + 0.15, s3.iloc[-1], f"Kab. {KAB}", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(th3[-1] + 0.15, sp.iloc[-1], nm(PROV), color=ABU_TUA, va="center", fontsize=9)
ax.set_xlim(th3[0] - 0.6, th3[-1] + 1.5)
ax.set_ylim(0, s3.max() * 1.2)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.set_xticks(th3)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{koma(x, 0)}%"))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Penduduk miskin (%)")
ax.set_title(f"Persentase Penduduk Miskin Kabupaten {KAB} dibandingkan Target RPJMN, 2017–2026", loc="left", fontsize=11, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + "\nTarget: RPJMN 2020–2024 (Perpres 18/2020) & RPJMN 2025–2029 (Perpres 12/2025), target nasional sebagai acuan.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_miskin_KabSampang_vs_target_RPJMN.png")

# ---------- Grafik 4 ----------
g4 = lk[2026].sort_values(ascending=False).head(6)
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.bar([kab(w).replace(" ", "\n", 1) for w in g4.index], g4.values, color=[SOROT if w == KAB else ABU for w in g4.index],
       width=0.62, edgecolor="white", linewidth=1)
for i, (w, v) in enumerate(g4.items()):
    ax.text(i, v + 0.3, koma(v) + "%", ha="center", fontsize=9, color=TEKS, fontweight="bold" if w == KAB else "normal")
ax.axhline(pp.loc[PROV, 2026], color=ABU_TUA, ls="--", lw=1.2)
ax.set_xlim(-0.6, 6.5)
ax.text(6.45, pp.loc[PROV, 2026] + 0.3, f"{nm(PROV)}\n{koma(pp.loc[PROV, 2026])}%", ha="right", va="bottom", fontsize=8.5, color=TEKS2)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{koma(x, 0)}%"))
ax.set_ylim(0, g4.max() * 1.15)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.set_ylabel("Penduduk miskin Maret 2026 (%)")
ax.set_title(f"Enam Kabupaten dengan Persentase Kemiskinan Tertinggi di {nm(PROV)}, 2026", loc="left", fontsize=11, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik4_bar_miskin_6_kabkota_tertinggi.png")


# ---------- 4 Excel siap grafik ----------
def tulis(nama, utama, catatan, rincian=None, judul_rincian="rincian"):
    f = OUT / nama
    with pd.ExcelWriter(f, engine="openpyxl") as w:
        utama.to_excel(w, sheet_name="data_grafik", index=False)
        if rincian is not None:
            rincian.to_excel(w, sheet_name=judul_rincian, index=False)
        pd.DataFrame({"keterangan": catatan + [SUMBER + " API resmi webapi.bps.go.id (var 185, 192, 497 domain 3500)."]}) \
            .to_excel(w, sheet_name="keterangan", index=False)
    wb = load_workbook(f)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(12, min(70, max(len(str(c.value or "")) for c in col) + 2))
            for c in col[1:]:
                if isinstance(c.value, float):
                    c.number_format = "0.00"
        ws.freeze_panes = "A2"
    wb.save(f)


d1 = pd.DataFrame({"Provinsi": lab, "Rata-rata jumlah penduduk miskin 2020-2026 (ribu jiwa)": g1["rata"].round(2).values}).iloc[::-1]
r1 = pj[th1].round(2).reset_index().rename(columns={"wilayah": "Provinsi"})
r1["Provinsi"] = r1["Provinsi"].map(nm)
tulis("1_bar_jumlah_miskin_provinsi.xlsx", d1, [
    "Grafik 1 (BAR): rata-rata jumlah penduduk miskin Maret 2020-2026 per provinsi (ribu jiwa), urut tertinggi. Jawa Timur tertinggi.",
    "Jumlah (bukan persen) dipakai karena menunjukkan BESARNYA masalah; provinsi berpenduduk besar wajar tinggi -> sebut di naskah.",
    "*Provinsi pemekaran 2022: rata-rata tahun yang tersedia saja."], r1, "per_tahun_semua_provinsi")
d2 = pd.DataFrame({"Tahun": th1, "Jawa Timur (ribu jiwa)": pj.loc[PROV, th1].round(2).values,
                   "Jawa Barat (ribu jiwa)": pj.loc["JAWA BARAT", th1].round(2).values, "Jawa Tengah (ribu jiwa)": pj.loc["JAWA TENGAH", th1].round(2).values,
                   "Jawa Timur (%)": pp.loc[PROV, th1].round(2).values})
tulis("2_line_jumlah_miskin_JawaTimur.xlsx", d2, [
    "Grafik 2 (LINE): jumlah penduduk miskin Jawa Timur Maret 2020-2026 (+ Jabar & Jateng sbg pembanding).",
    "Naik saat COVID (2020-2021), lalu TURUN 2021-2026 kecuali 2023 naik tipis (+7,5 ribu) -> tulis 'cenderung turun sejak 2021', bukan 'turun terus'.",
    "Kolom 'Jawa Timur (%)' = persentase (jangan digambar di sumbu yang sama dgn ribu jiwa; buat grafik terpisah kalau perlu)."])
d3 = pd.DataFrame({"Tahun": th3, "Kab. Sampang (%)": s3.round(2).values, "Jawa Timur (%)": sp.round(2).values,
                   "Target RPJMN batas bawah (%)": [None, None, None] + [T_LAMA[0]] * 5 + [T_BARU[0]] * 2,
                   "Target RPJMN batas atas (%)": [None, None, None] + [T_LAMA[1]] * 5 + [T_BARU[1]] * 2})
r3 = lk.round(2).reset_index().rename(columns={"wilayah": "Kab/Kota"})
r3["Kab/Kota"] = r3["Kab/Kota"].map(kab)
tulis("3_line_miskin_KabSampang_vs_target_RPJMN.xlsx", d3, [
    "Grafik 3 (LINE): persentase penduduk miskin Kab. Sampang 2017-2026 vs target RPJMN (tidak pernah tercapai; ~3x lipat target).",
    "Target RPJMN 2020-2024 = 6,5-7,0% pd 2024 (Perpres 18/2020; sumber lain menyebut 6-7%); RPJMN 2025-2029 = 4,5-5,0% pd 2029 (Perpres 12/2025). CEK ULANG di dokumen resmi.",
    "Target = target NASIONAL sbg acuan. 2017-2019 kosong (sebelum RPJMN 2020-2024).",
    "Sampang = persentase kemiskinan TERTINGGI di Jawa Timur di SETIAP tahun 2017-2026. Lembar semua_kabkota_Jatim = 38 kab/kota."],
    r3, "semua_kabkota_Jatim")
d4 = pd.DataFrame({"Kabupaten/Kota": [kab(w) for w in g4.index], "Penduduk miskin Maret 2026 (%)": g4.round(2).values,
                   "Jawa Timur 2026 (%)": round(pp.loc[PROV, 2026], 2)})
tulis("4_bar_miskin_6_kabkota_tertinggi_Jatim.xlsx", d4, [
    "Grafik 4 (BAR): 6 kabupaten dengan persentase kemiskinan tertinggi di Jawa Timur, Maret 2026. Kab. Sampang tertinggi.",
    "Kolom 'Jawa Timur 2026 (%)' = garis pembanding provinsi (combo chart: ubah seri ini jadi Line)."],
    lk[[2026]].sort_values(2026, ascending=False).round(2).reset_index().rename(columns={"wilayah": "Kab/Kota", 2026: "Persen 2026"}), "semua_kabkota_2026")
print(f"💾 {OUT}")
print(d2.to_string(index=False))
print(d4.to_string(index=False))


# ---------- Grafik 4b: gaya PER TAHUN (5 kab/kota tertinggi tiap tahun, Sampang merah & paling kanan) ----------
MERAH, BIRU = "#d62728", "#4a7ebb"
th4 = list(range(2022, 2027))
fig, ax = plt.subplots(figsize=(11, 4.8))
x, ticks, labels, tengah, baris4 = 0, [], [], [], []
for t in th4:
    top5 = lk[t].sort_values(ascending=False).head(5).sort_values()          # urut naik -> tertinggi paling kanan
    awal = x
    for w, v in top5.items():
        ax.bar(x, v, color=MERAH if w == KAB else BIRU, width=0.55)
        ax.text(x, v + 0.3, koma(v), ha="center", fontsize=8.5 if w == KAB else 7.5, color=TEKS,
                fontweight="bold" if w == KAB else "normal")
        ticks.append(x); labels.append(w.upper()); baris4.append({"Tahun": t, "Kabupaten/Kota": kab(w), "Persentase penduduk miskin (%)": round(v, 2)})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    ax.axvline(x - 0.5 + 0.5, color="#dddddd", lw=1) if t != th4[-1] else None
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.42, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{koma(v, 0)}%"))
ax.set_ylim(0, lk[th4].max().max() * 1.15)
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Penduduk miskin (%)")
ax.set_title(f"Lima Kabupaten/Kota dengan Persentase Penduduk Miskin Tertinggi di {nm(PROV)}, 2022–2026", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.36)
fig.text(0.01, 0.01, SUMBER + " Merah = Kabupaten Sampang.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik4b_bar_per_tahun_5_kabkota_tertinggi.png")
d4b = pd.DataFrame(baris4)
lebar4b = pd.DataFrame({t: lk[t].sort_values(ascending=False).head(5).round(2).reset_index().apply(lambda r: f"{kab(r['wilayah'])}: {koma(r[t])}", axis=1).values for t in th4})
lebar4b.index = [f"Peringkat {i}" for i in range(1, 6)]
tulis("4b_bar_per_tahun_5_kabkota_tertinggi_Jatim.xlsx", d4b, [
    "Grafik 4b (BAR per tahun, gaya contoh): 5 kab/kota persentase kemiskinan tertinggi di Jawa Timur tiap tahun 2022-2026, urut naik dlm tiap tahun; Kab. Sampang (merah) SELALU tertinggi.",
    "Cara di Excel: blok kolom Tahun s/d Persentase -> Insert -> Clustered Column. Excel otomatis mengelompokkan label 2 tingkat (Tahun lalu Kab/Kota). Warnai batang Sampang merah: klik batang 2x (pilih satu batang) -> Fill -> merah.",
    "Lembar peringkat_per_tahun = daftar 5 teratas tiap tahun (dari tertinggi)."],
    lebar4b.reset_index().rename(columns={"index": "Peringkat"}), "peringkat_per_tahun")
print("✅ grafik 4b per tahun")

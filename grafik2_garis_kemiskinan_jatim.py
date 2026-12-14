"""
Grafik 2 PENGGANTI (paket kemiskinan Jatim): GARIS KEMISKINAN Jawa Timur Maret 2020-2026 (perkotaan & perdesaan) yang NAIK SETIAP TAHUN.
Data: API BPS var 195 domain 0000 (Garis Kemiskinan (Rupiah/Kapita/Bulan) Menurut Provinsi dan Daerah) -> data/bps_gk_prov.parquet.
Hasil: folder baru Downloads/GRAFIK KEMISKINAN 2020-2026 (GRAFIK 2 NAIK)/ berisi grafik 1, 3, 4 (salinan versi FINAL) + grafik 2 baru + Excel-nya.
"""
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

SOROT, ABU_TUA, TEKS, TEKS2 = "#257de0", "#8a8a8a", "#191919", "#666666"
ASAL = Path.home() / "Downloads" / "GRAFIK KEMISKINAN 2020-2026 (FINAL)"
OUT = Path.home() / "Downloads" / "GRAFIK KEMISKINAN 2020-2026 (GRAFIK 2 NAIK)"
OUT.mkdir(parents=True, exist_ok=True)
SUMBER = "Sumber: BPS, Survei Sosial Ekonomi Nasional (Susenas) Maret, diolah."
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
ribu = lambda x: f"{x / 1000:,.0f}".replace(",", ".")

g = pd.read_parquet("data/bps_gk_prov.parquet")
g = g[g["periode"].str.contains("Maret") & (g["wilayah"] == "JAWA TIMUR")]
th = list(range(2020, 2027))
w = g.pivot_table(index="turvar", columns="tahun", values="nilai")[th]
kota, desa = w.loc["Perkotaan"], w.loc["Perdesaan"]
assert (kota.diff().dropna() > 0).all() and (desa.diff().dropna() > 0).all(), "garis kemiskinan TIDAK naik tiap tahun"

fig, ax = plt.subplots(figsize=(7.5, 4.3))
for s, warna, nama, geser in ((kota, SOROT, "Perkotaan", 10), (desa, ABU_TUA, "Perdesaan", -15)):
    ax.plot(th, s, color=warna, lw=2.4 if warna == SOROT else 2, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
    for x, y in zip(th, s):
        ax.annotate(ribu(y), (x, y), textcoords="offset points", xytext=(0, geser), ha="center", fontsize=8, color=TEKS,
                    va="bottom" if geser > 0 else "top")
    ax.text(th[-1] + 0.2, s.iloc[-1], nama, color=warna, va="center", fontsize=9, fontweight="bold" if warna == SOROT else "normal")
ax.set_xlim(th[0] - 0.4, th[-1] + 1.3)
ax.set_ylim(300000, 700000)
ax.set_xticks(th)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: ribu(x)))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Garis kemiskinan (ribu Rp/kapita/bulan)")
ax.set_title("Garis Kemiskinan Jawa Timur, 2020–2026", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + " Sumbu tegak dimulai dari Rp300 ribu.", fontsize=7.5, color=TEKS2, ha="left", va="top")
fig.savefig(OUT / "grafik2_line_garis_kemiskinan_JawaTimur.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.close(fig)

d = pd.DataFrame({"Tahun": th, "Perkotaan (Rp/kapita/bulan)": kota.values, "Perdesaan (Rp/kapita/bulan)": desa.values})
f = OUT / "2_line_garis_kemiskinan_JawaTimur.xlsx"
with pd.ExcelWriter(f, engine="openpyxl") as wr:
    d.to_excel(wr, sheet_name="data_grafik", index=False)
    pd.DataFrame({"keterangan": [
        "Grafik 2 (LINE): garis kemiskinan Jawa Timur Maret 2020-2026, perkotaan & perdesaan (Rp/kapita/bulan). NAIK SETIAP TAHUN.",
        f"Kenaikan 2020-2026: perkotaan +{kota.iloc[-1] / kota.iloc[0] - 1:.1%}, perdesaan +{desa.iloc[-1] / desa.iloc[0] - 1:.1%}.",
        "Arti: batas pengeluaran minimum agar tidak tergolong miskin terus naik -> penduduk hampir miskin makin rentan jatuh miskin.",
        "CATATAN JUJUR: garis kemiskinan naik di HAMPIR SEMUA provinsi (sebagian besar karena inflasi harga kebutuhan pokok), bukan khas Jawa Timur.",
        "BPS tidak menerbitkan angka gabungan perkotaan+perdesaan di tabel ini (var 195), jadi ditampilkan terpisah.",
        SUMBER + " API resmi webapi.bps.go.id, var 195 (Garis Kemiskinan Menurut Provinsi dan Daerah)."]}) \
        .to_excel(wr, sheet_name="keterangan", index=False)
wb = load_workbook(f)
for ws in wb.worksheets:
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(14, min(90, max(len(str(c.value or "")) for c in col) + 2))
        for c in col[1:]:
            if isinstance(c.value, (int, float)) and c.column > 1:
                c.number_format = "#,##0"
wb.save(f)

for nama in ("grafik1_bar_jumlah_miskin_provinsi.png", "1_bar_jumlah_miskin_provinsi.xlsx",
             "grafik3_line_miskin_KabSampang_vs_target_RPJMN.png", "3_line_miskin_KabSampang_vs_target_RPJMN.xlsx",
             "grafik4_bar_per_tahun_5_kabkota_tertinggi.png", "4_bar_per_tahun_5_kabkota_tertinggi_Jatim.xlsx"):
    shutil.copy2(ASAL / nama, OUT / nama)
print(f"💾 {OUT}")
print(d.to_string(index=False))

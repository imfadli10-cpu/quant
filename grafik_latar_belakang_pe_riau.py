"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI): PERTUMBUHAN EKONOMI Riau -> Kabupaten Bengkalis. Sumber: BPS.
  1. Line : laju pertumbuhan ekonomi Riau vs Indonesia 2018-2025 (Riau di bawah nasional kecuali 2020)       [var 291]
  2. Line : pertumbuhan ekonomi Kab. Bengkalis 2021-2025 vs target RPJMN (tidak pernah tercapai)       [var 2194, dihitung]
  3. Bar  : per tahun 2021-2025, 5 kab/kota pertumbuhan TERENDAH di Riau (Bengkalis merah = SELALU terendah)
Pertumbuhan kab/kota = perubahan PDRB ADHK 2010 (var 2194 'PDRB', menurut pengeluaran) dari tahun sebelumnya.
Target: RPJMN 2020-2024 pertumbuhan 5,6-6,2%/thn (Setkab); RPJMN 2025-2029: 5,3% (2025) menuju 8% (2029) -> CEK dokumen resmi.
Hasil: Downloads/GRAFIK PERTUMBUHAN EKONOMI RIAU - BENGKALIS/
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

SOROT, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
OUT = Path.home() / "Downloads" / "GRAFIK PERTUMBUHAN EKONOMI RIAU - BENGKALIS"
OUT.mkdir(parents=True, exist_ok=True)
SUMBER = "Sumber: BPS, PDRB atas dasar harga konstan 2010, diolah."
KAB = "Bengkalis"
T_LAMA, T_BARU = (5.6, 6.2), 5.3
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:.{n}f}".replace(".", ",").replace("-", "−")
pct = FuncFormatter(lambda x, _: f"{koma(x, 0)}%")


def simpan(fig, f):
    fig.savefig(OUT / f, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def tulis(nama, utama, catatan, rincian=None, judul_rincian="rincian"):
    f = OUT / nama
    with pd.ExcelWriter(f, engine="openpyxl") as w:
        utama.to_excel(w, sheet_name="data_grafik", index=False)
        if rincian is not None:
            rincian.to_excel(w, sheet_name=judul_rincian, index=False)
        pd.DataFrame({"keterangan": catatan + [SUMBER + " API resmi webapi.bps.go.id (var 291 provinsi, var 2194 kab/kota)."]}) \
            .to_excel(w, sheet_name="keterangan", index=False)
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


prov = pd.read_parquet("data/bps_prov_6thn.parquet")
prov = prov[prov["var"] == 291].assign(tahun=lambda x: x["tahun"].astype(int)).pivot_table(index="wilayah", columns="tahun", values="nilai")
g = pd.read_parquet("data/bps_var_2194.parquet")
g = g[(g["turvar"] == "PDRB") & g["kode"].str.startswith("14") & ~g["kode"].str.endswith("00")]
lk = (g.pivot_table(index="wilayah", columns="tahun", values="nilai").pct_change(axis=1) * 100)
TH1, TH = list(range(2018, 2026)), list(range(2021, 2026))
riau, indo = prov.loc["RIAU", TH1], prov.loc["INDONESIA", TH1]
assert (riau < indo).drop(2020).all() and riau[2020] > indo[2020], "pola Riau vs nasional berubah"
assert all(lk[t].idxmin() == KAB for t in TH), "Bengkalis tidak selalu terendah"

# ---------- Grafik 1 ----------
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.axhline(0, color="#bbbbbb", lw=0.8)
ax.plot(TH1, indo, color=ABU_TUA, lw=1.8, ls="--", marker="o", ms=5)
ax.plot(TH1, riau, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y, yi in zip(TH1, riau, indo):
    atas = y > yi
    off = (34, -4) if x == 2020 else ((14 if x == 2021 else 0), (9 if atas else -17))
    ax.annotate(koma(y) + "%", (x, y), textcoords="offset points", xytext=off, ha="center", va="center" if x == 2020 else "baseline",
                fontsize=8.5, color=SOROT, fontweight="bold", bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
    ax.annotate(koma(yi), (x, yi), textcoords="offset points", xytext=(0, -15 if atas else 8), ha="center", fontsize=7.5, color=TEKS2)
ax.text(TH1[-1] + 0.2, riau.iloc[-1] - 0.3, "Riau", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH1[-1] + 0.2, indo.iloc[-1] + 0.3, "Indonesia", color=ABU_TUA, va="center", fontsize=9)
ax.set_xlim(TH1[0] - 0.5, TH1[-1] + 1.2)
ax.set_ylim(-3.5, 7.5)
ax.set_xticks(TH1)
ax.yaxis.set_major_locator(MultipleLocator(2))
ax.yaxis.set_major_formatter(pct)
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Laju pertumbuhan ekonomi (%)")
ax.set_title("Laju Pertumbuhan Ekonomi Riau dan Indonesia, 2018–2025", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_line_pertumbuhan_Riau_vs_Indonesia.png")

# ---------- Grafik 2 ----------
s = lk.loc[KAB, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between([2020.5, 2024.5], *T_LAMA, color="#e3e3e3", lw=0)
ax.plot([2024.5, 2025.5], [T_BARU, T_BARU], color=ABU_TUA, lw=2.5)
ax.text(2022.5, T_LAMA[1] + 0.15, "Target RPJMN 2020–2024: 5,6–6,2%", ha="center", va="bottom", fontsize=8.5, color=TEKS)
ax.text(2025, T_BARU + 0.15, "Target RPJMN\n2025: 5,3%", ha="center", va="bottom", fontsize=7.5, color=TEKS)
ax.plot(TH, s, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(TH, s):
    ax.annotate(koma(y) + "%", (x, y), textcoords="offset points", xytext=(0, -16), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.15, s.iloc[-1], f"Kab. {KAB}", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.2)
ax.set_ylim(-1, 8)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(1))
ax.yaxis.set_major_formatter(pct)
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Laju pertumbuhan ekonomi (%)")
ax.set_title(f"Pertumbuhan Ekonomi Kabupaten {KAB} dibandingkan Target RPJMN, 2021–2025", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + "\nTarget: RPJMN 2020–2024 (Perpres 18/2020) & RPJMN 2025–2029 (Perpres 12/2025), target nasional sebagai acuan.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_pertumbuhan_Bengkalis_vs_target_RPJMN.png")

# ---------- Grafik 3: per tahun, 5 terendah ----------
fig, ax = plt.subplots(figsize=(12, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
for t in TH:
    bot5 = lk[t].sort_values().head(5).sort_values(ascending=False)          # urut turun -> TERENDAH paling kanan
    awal = x
    for w, v in bot5.items():
        ax.bar(x, v, color=MERAH if w == KAB else BIRU, width=0.55)
        ax.text(x, v + 0.08, koma(v), ha="center", fontsize=8.5 if w == KAB else 6.8, color=TEKS, fontweight="bold" if w == KAB else "normal")
        nama = w if w.startswith("Kota") else f"Kab. {w}"
        ticks.append(x)
        labels.append(nama.upper().replace("KAB. ", "").replace("KEPULAUAN ", "KEP. "))
        baris.append({"Tahun": t, "Kabupaten/Kota": nama, "Laju pertumbuhan ekonomi (%)": round(v, 2)})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.62, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.yaxis.set_major_locator(MultipleLocator(1))
ax.yaxis.set_major_formatter(pct)
ax.set_ylim(0, 6)
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Laju pertumbuhan ekonomi (%)")
ax.set_title("Lima Kabupaten/Kota dengan Pertumbuhan Ekonomi Terendah di Riau, 2021–2025", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.5)
fig.text(0.01, 0.01, SUMBER + " Merah = Kabupaten Bengkalis. Semua batang = kabupaten.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik3_bar_per_tahun_5_kabkota_pertumbuhan_terendah_Riau.png")

# ---------- Excel ----------
tulis("1_line_pertumbuhan_Riau_vs_Indonesia.xlsx", pd.DataFrame({"Tahun": TH1, "Riau (%)": riau.values, "Indonesia (%)": indo.values}), [
    "Grafik 1 (LINE): laju pertumbuhan ekonomi (PDRB ADHK 2010) Riau vs Indonesia 2018-2025: Riau di bawah nasional di SEMUA tahun KECUALI 2020 (COVID: Riau -1,13% vs nasional -2,07%, kontraksi Riau lebih ringan).",
    "Catatan: Riau BUKAN provinsi dgn pertumbuhan terendah (peringkat 10 terendah rata-rata 2021-2025); pesan grafik = 'selalu di bawah nasional'."])
tulis("2_line_pertumbuhan_Bengkalis_vs_target_RPJMN.xlsx", pd.DataFrame({
    "Tahun": TH, "Kab. Bengkalis (%)": s.round(2).values, "Target batas bawah (%)": [T_LAMA[0]] * 4 + [T_BARU],
    "Target batas atas (%)": [T_LAMA[1]] * 4 + [T_BARU]}), [
    "Grafik 2 (LINE): pertumbuhan ekonomi Kab. Bengkalis 2021-2025 (0,51-2,93%) SELALU jauh di bawah target RPJMN.",
    "Dihitung sendiri: (PDRB ADHK 2010 tahun t / tahun t-1 - 1) x 100, dari BPS var 2194 (PDRB menurut pengeluaran kab/kota).",
    "Target RPJMN 2020-2024 = 5,6-6,2%/thn (Setkab, Perpres 18/2020); 2025 = 5,3% (RPJMN 2025-2029 thn pertama, Perpres 12/2025). CEK dokumen resmi.",
    "Penyebab yg bisa dibahas: Bengkalis bergantung pada migas (produksi minyak Blok Rokan menurun)."])
tulis("3_bar_per_tahun_5_kabkota_pertumbuhan_terendah_Riau.xlsx", pd.DataFrame(baris), [
    "Grafik 3 (BAR per tahun): 5 kab/kota dgn pertumbuhan ekonomi TERENDAH di Riau 2021-2025, urut turun; Kab. Bengkalis (merah) SELALU terendah.",
    "2020 TIDAK dimasukkan: tahun COVID, terendah = Kota Pekanbaru (-4,41%), Bengkalis kedua (-3,30%).",
    "Cara di Excel: blok tabel -> Insert -> Clustered Column; warnai batang Bengkalis merah."],
    lk[list(range(2020, 2026))].round(2).sort_values(2025).reset_index().rename(columns={"wilayah": "Kab/Kota"}), "semua_kabkota_Riau")
print(f"💾 {OUT}")

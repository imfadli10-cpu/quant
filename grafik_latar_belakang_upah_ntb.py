"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI/KETENAGAKERJAAN, tingkat PROVINSI): NUSA TENGGARA BARAT, 2021-2025 (semua grafik rentang sama).
  1. Line : TPT NTB vs Indonesia (pembuka: pengangguran NTB terlihat rendah = bagus)
  2. Bar  : per tahun, 5 provinsi UPAH RATA-RATA PER JAM TERENDAH (NTB merah) -> NTB selalu terendah 2021-2025
  3. Line : Tingkat setengah pengangguran NTB vs Indonesia -> NTB sekitar 2x nasional
Data: BPS API var 543 (TPT provinsi, Agustus), 1172 (Upah rata-rata per jam pekerja menurut provinsi), 1181 (Tingkat setengah pengangguran menurut provinsi).
JUJUR: upah per jam 2020 NTB peringkat 2 terendah (Jawa Tengah lebih rendah); setengah pengangguran 2025 NTB peringkat 2 (Papua Tengah lebih tinggi).
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, str(Path(__file__).parent))
from ambil_api_bps import tabel  # noqa: E402

SOROT, ABU, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
TH = list(range(2021, 2026))
PROV = "NUSA TENGGARA BARAT"
OUT = Path.home() / "Downloads" / "GRAFIK UPAH PER JAM NTB 2021-2025"
OUT.mkdir(parents=True, exist_ok=True)
L_TPT = "https://www.bps.go.id/id/statistics-table/2/NTQzIzI%3D/tingkat-pengangguran-terbuka-menurut-provinsi.html"
L_UPAH = "https://www.bps.go.id/id/statistics-table/2/MTE3MiMy/upah-rata---rata-per-jam-pekerja-menurut-provinsi.html"
L_SP = "https://www.bps.go.id/id/statistics-table/2/MTE4MSMy/tingkat-setengah-pengangguran-menurut-provinsi.html"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:,.{n}f}".replace(",", "#").replace(".", ",").replace("#", ".")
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
def pisah(t):
    ind = [i for i in t.index if i.upper().startswith("INDONESIA")][0]
    return t.drop(index=ind), t.loc[ind]
TPT, tpt_ind = pisah(tabel(543, lambda s: True, lambda s: s == "Agustus", range(2020, 2026)))
UP, up_ind = pisah(tabel(1172, lambda s: True, lambda s: True, range(2020, 2026)))
SP, sp_ind = pisah(tabel(1181, lambda s: True, lambda s: True, range(2020, 2026)))
assert all(UP[t].idxmin() == PROV for t in TH), "NTB tidak selalu terendah"
rk_up = UP.rank(method="min").loc[PROV].astype(int); rk_tpt = TPT.rank(method="min").loc[PROV].astype(int); rk_sp = SP.rank(ascending=False, method="min").loc[PROV].astype(int)
print("peringkat upah (1=terendah):", rk_up.to_dict(), "| TPT (1=terendah):", rk_tpt.to_dict(), "| setengah pengangguran (1=tertinggi):", rk_sp.to_dict())

# ---------- Grafik 1: TPT NTB vs Indonesia ----------
a1, b1 = TPT.loc[PROV, TH], tpt_ind[TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH, b1, color=ABU_TUA, lw=2.2, marker="s", ms=6, markeredgecolor="white", markeredgewidth=1.2)
ax.plot(TH, a1, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, a1, b1):
    ax.annotate(koma(a), (x, a), textcoords="offset points", xytext=(0, -17), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
    ax.annotate(koma(b), (x, b), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS2, fontweight="bold")
ax.text(TH[-1] + 0.25, a1.iloc[-1], "NTB", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.25, b1.iloc[-1], "Indonesia", color=TEKS2, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3); ax.set_ylim(0, 8); ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(2)); ax.grid(axis="y", color="#eeeeee"); ax.set_ylabel("TPT (%)")
ax.set_title(f"Tingkat Pengangguran Terbuka (TPT) Nusa Tenggara Barat dan Indonesia, {TH[0]}–{TH[-1]}", loc="left", fontsize=10, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, Tingkat Pengangguran Terbuka Menurut Provinsi, Agustus.", fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_line_TPT_NTB_vs_Indonesia.png")

# ---------- Grafik 2: 5 provinsi upah per jam terendah ----------
fig, ax = plt.subplots(figsize=(15, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
for t in TH:
    bot5 = UP[t].dropna().sort_values().head(5).sort_values(ascending=False)   # TERENDAH paling kanan
    awal = x
    for p, v in bot5.items():
        ax.bar(x, v / 1000 - 8, bottom=8, color=MERAH if p == PROV else BIRU, width=0.55)
        ax.text(x, v / 1000 + 0.15, koma(v, 0), ha="center", fontsize=7.8 if p == PROV else 6, color=TEKS, fontweight="bold" if p == PROV else "normal")
        ticks.append(x); labels.append({"NUSA TENGGARA BARAT": "NTB", "NUSA TENGGARA TIMUR": "NTT"}.get(p.upper(), p.upper()))
        baris.append({"Tahun": t, "Provinsi": nm(p), "Upah rata-rata per jam (Rp)": v}); x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]: ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks); ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah: ax.text(c, -0.72, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.set_ylim(8, 18); ax.yaxis.set_major_locator(MultipleLocator(2)); ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Upah per jam (ribu Rp)")
ax.set_title(f"Lima Provinsi dengan Upah Rata-rata per Jam Pekerja Terendah, {TH[0]}–{TH[-1]}", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.48)
fig.text(0.01, 0.01, "Sumber: BPS, Upah Rata-Rata Per Jam Pekerja Menurut Provinsi (rupiah). Merah = Nusa Tenggara Barat (NTB). Sumbu tegak dimulai dari Rp8 ribu.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik2_bar_per_tahun_5_provinsi_upah_per_jam_terendah.png")

# ---------- Grafik 3: setengah pengangguran NTB vs Indonesia ----------
a3, b3 = SP.loc[PROV, TH], sp_ind[TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between(TH, b3, a3, color=SOROT, alpha=0.08, lw=0)
ax.plot(TH, b3, color=ABU_TUA, lw=2.2, marker="s", ms=6, markeredgecolor="white", markeredgewidth=1.2)
ax.plot(TH, a3, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, a3, b3):
    ax.annotate(koma(a), (x, a), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
    ax.annotate(koma(b), (x, b), textcoords="offset points", xytext=(0, -17), ha="center", fontsize=8.5, color=TEKS2, fontweight="bold")
ax.text(TH[-1] + 0.25, a3.iloc[-1], "NTB", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.25, b3.iloc[-1], "Indonesia", color=TEKS2, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3); ax.set_ylim(0, 20); ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5)); ax.grid(axis="y", color="#eeeeee"); ax.set_ylabel("Setengah pengangguran (%)")
ax.set_title(f"Tingkat Setengah Pengangguran Nusa Tenggara Barat dan Indonesia, {TH[0]}–{TH[-1]}", loc="left", fontsize=10, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, Tingkat Setengah Pengangguran Menurut Provinsi.\nSetengah pengangguran = bekerja < 35 jam/minggu dan masih mencari/bersedia menerima pekerjaan lain.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_setengah_pengangguran_NTB_vs_Indonesia.png")

# ---------- Excel ----------
RT = f"{TH[0]}-{TH[-1]}"
tulis("1_line_TPT_NTB_vs_Indonesia.xlsx", pd.DataFrame({"Tahun": TH, "TPT NTB (%)": a1.values, "TPT Indonesia (%)": b1.values, "Peringkat NTB (1 = terendah)": rk_tpt[TH].values}), [
    f"Grafik 1 (LINE, pembuka): TPT NTB {RT} jauh di bawah Indonesia (termasuk yang terendah se-Indonesia) -> terlihat bagus.",
    "Narasi: 'pengangguran terbuka NTB rendah, TETAPI kualitas pekerjaannya rendah: upah per jam paling kecil se-Indonesia (grafik 2) dan setengah pengangguran sekitar 2x nasional (grafik 3)'.",
    "Sumber: BPS, Tingkat Pengangguran Terbuka Menurut Provinsi (Agustus). Link: " + L_TPT], TPT.round(2).reset_index().rename(columns={"index": "Provinsi"}), "TPT_semua_provinsi")
tulis("2_bar_per_tahun_5_provinsi_upah_per_jam_terendah.xlsx", pd.DataFrame(baris), [
    f"Grafik 2 (BAR per tahun): 5 provinsi dengan upah rata-rata per jam pekerja TERENDAH {RT}; NTB merah dan SELALU terendah.",
    f"JUJUR: pada 2020 NTB peringkat 2 terendah (Jawa Tengah Rp{koma(UP.loc['JAWA TENGAH', 2020], 0)} < NTB Rp{koma(UP.loc[PROV, 2020], 0)}). Karena itu rentang grafik {RT}.",
    "Provinsi pemekaran Papua (4 provinsi) baru ada sejak 2024.",
    "Sumber: BPS, Upah Rata-Rata Per Jam Pekerja Menurut Provinsi (rupiah). Link: " + L_UPAH], UP.reset_index().rename(columns={"index": "Provinsi"}), "upah_semua_provinsi")
tulis("3_line_setengah_pengangguran_NTB_vs_Indonesia.xlsx", pd.DataFrame({"Tahun": TH, "Setengah pengangguran NTB (%)": a3.values, "Setengah pengangguran Indonesia (%)": b3.values,
      "NTB / Indonesia (kali)": (a3 / b3).round(2).values, "Peringkat NTB (1 = tertinggi)": rk_sp[TH].values}), [
    f"Grafik 3 (LINE): setengah pengangguran NTB {RT} SELALU jauh di atas Indonesia (sekitar 1,7-2,0 kali).",
    f"JUJUR: NTB tertinggi se-Indonesia 2020-2024, tetapi 2025 peringkat 2 (Papua Tengah {koma(SP.loc['PAPUA TENGAH', 2025])}%). Tren NTB naik-turun, bukan naik terus.",
    "Pembanding = angka Indonesia, karena pemerintah TIDAK menetapkan target resmi untuk upah per jam maupun setengah pengangguran (target RPJMN ada untuk TPT).",
    "Sumber: BPS, Tingkat Setengah Pengangguran Menurut Provinsi. Link: " + L_SP], SP.round(2).reset_index().rename(columns={"index": "Provinsi"}), "SP_semua_provinsi")
print("OK", OUT)

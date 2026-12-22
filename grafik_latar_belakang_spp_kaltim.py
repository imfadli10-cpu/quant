"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI-gender, tingkat PROVINSI): SUMBANGAN PENDAPATAN PEREMPUAN KALIMANTAN TIMUR, 2020-2024
(semua grafik rentang sama). Sumbangan pendapatan perempuan = indikator BAIK (makin tinggi makin setara) -> masalah = TERENDAH.
  1. Line : PDRB per kapita (harga berlaku) Kaltim vs Indonesia (pembuka: Kaltim peringkat 2 nasional = "kaya")
  2. Bar  : per tahun, 5 provinsi sumbangan pendapatan perempuan TERENDAH (Kaltim merah) -> Kaltim SELALU terendah
  3. Line : IDG Kaltim vs IDG Indonesia vs TARGET IDG Renstra KemenPPPA 2020-2024 (sumbangan pendapatan = komponen IDG)
Data: BPS API var 288 (PDRB per kapita), 467 (Sumbangan Pendapatan Perempuan), 468 (IDG).
Target: Permen PPPA No. 6 Tahun 2021 (Renstra KemenPPPA 2020-2024), Tabel 4.2, hlm. 150 PDF.
Sumbangan pendapatan perempuan TIDAK punya target sendiri (dicek di Renstra, Kepmen PPPA 130/2023, Renstra DP3A Kaltim) -> pakai target IDG.
Data BPS sumbangan pendapatan & IDG baru sampai 2024 -> rentang 2020-2024.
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
PROV = "KALIMANTAN TIMUR"
OUT = Path.home() / "Downloads" / "GRAFIK SUMBANGAN PENDAPATAN PEREMPUAN KALTIM 2020-2024"
OUT.mkdir(parents=True, exist_ok=True)
# Target IDG NASIONAL, Renstra KemenPPPA 2020-2024 (Permen PPPA 6/2021, Tabel 4.2, Indikator Kinerja SS 1 butir b); baseline 2019 = 75,24
TARGET_IDG = {2020: 73.25, 2021: 73.50, 2022: 73.74, 2023: 73.97, 2024: 74.18}
LINK_RENSTRA = "https://peraturan.bpk.go.id/Download/294812/Nomer%206%20Tahun%202021.pdf"
LINK_SPP = "https://www.bps.go.id/id/statistics-table/2/NDY3IzI%3D/sumbangan-pendapatan-perempuan.html"
LINK_IDG = "https://www.bps.go.id/id/statistics-table/2/NDY4IzI%3D/indeks-pemberdayaan-gender--idg-.html"
LINK_PDRB = "https://www.bps.go.id/id/statistics-table/2/Mjg4IzI%3D/-seri-2010--produk-domestik-regional-bruto-per-kapita.html"
LINK_KEPMEN = "https://jdih.kemenpppa.go.id/ (Keputusan Menteri PPPA No. 130 Tahun 2023 tentang Indikator Kinerja Utama KemenPPPA 2020-2024)"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:,.{n}f}".replace(",", "_").replace(".", ",").replace("_", ".")
nm = lambda w: w.title().replace("Dki", "DKI").replace("Di ", "DI ")
SINGKAT = {"KALIMANTAN TIMUR": "KALTIM", "KALIMANTAN UTARA": "KALTARA", "KEP. BANGKA BELITUNG": "BABEL", "KEPULAUAN RIAU": "KEPRI",
           "KEP. RIAU": "KEPRI", "PAPUA BARAT DAYA": "PAPUA BRT DAYA"}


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

num = lambda t: t.apply(pd.to_numeric, errors="coerce")
pdrb = num(tabel(288, lambda s: s == "Harga Berlaku", lambda s: s == "Tahun", TH))
spp = num(tabel(467, lambda s: True, lambda s: s == "Tahun", TH))
idg = num(tabel(468, lambda s: True, lambda s: s == "Tahun", TH))
IND = [i for i in pdrb.index if i.upper() == "INDONESIA"][0]
PROVS = [i for i in pdrb.index if i != IND]                       # 38 provinsi (tabel 467/468 juga memuat kab/kota -> disaring)
assert len(PROVS) == 38 and all(p in spp.index and p in idg.index for p in PROVS)
S = spp.loc[PROVS, TH]
assert all(S[t].idxmin() == PROV for t in TH), "Kaltim tidak selalu terendah"
rank_pdrb = pdrb.loc[PROVS, TH].rank(ascending=False).loc[PROV].astype(int)
rank_idg = idg.loc[PROVS, TH].rank(ascending=False).loc[PROV].astype(int)
n_idg = idg.loc[PROVS, TH].notna().sum()
print("peringkat PDRB/kapita Kaltim:", rank_pdrb.tolist(), "| peringkat IDG Kaltim:", rank_idg.tolist(), "dari", n_idg.tolist())

# ---------- Grafik 1: PDRB per kapita Kaltim vs Indonesia (juta Rp) ----------
s1 = pdrb.loc[PROV, TH] / 1000
i1 = pdrb.loc[IND, TH] / 1000
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH, i1, color=ABU_TUA, lw=2.2, marker="s", ms=6, markeredgecolor="white", markeredgewidth=1.2)
ax.plot(TH, s1, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, s1, i1):
    ax.annotate(koma(a), (x, a), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
    ax.annotate(koma(b), (x, b), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS2, fontweight="bold")
ax.text(TH[-1] + 0.25, s1.iloc[-1], "Kalimantan\nTimur", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.25, i1.iloc[-1], "Indonesia", color=TEKS2, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3)
ax.set_ylim(0, 270)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(50))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Juta rupiah per orang per tahun")
ax.set_title(f"PDRB per Kapita Atas Dasar Harga Berlaku, Kalimantan Timur dan Indonesia, 2020–{TH[-1]}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, [Seri 2010] Produk Domestik Regional Bruto per Kapita (harga berlaku), diolah (ribu rupiah dibagi 1.000)."
         f"\nKalimantan Timur peringkat {rank_pdrb.min()} dari 34 provinsi (2020–2022) dan 38 provinsi (2023–2024) setiap tahun (setelah DKI Jakarta).", fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_line_PDRB_per_kapita_Kaltim_vs_Indonesia.png")

# ---------- Grafik 2: 5 provinsi sumbangan pendapatan perempuan TERENDAH per tahun ----------
fig, ax = plt.subplots(figsize=(15, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
BAWAH = 20
for t in TH:
    bot5 = S[t].dropna().sort_values().head(5).sort_values(ascending=False)          # TERENDAH paling kanan
    awal = x
    for p, v in bot5.items():
        ax.bar(x, v - BAWAH, bottom=BAWAH, color=MERAH if p == PROV else BIRU, width=0.55)
        ax.text(x, v + 0.12, koma(v), ha="center", fontsize=8.5 if p == PROV else 6.5, color=TEKS, fontweight="bold" if p == PROV else "normal")
        ticks.append(x)
        labels.append(SINGKAT.get(p.upper(), p.upper()))
        baris.append({"Tahun": t, "Provinsi": nm(p), "Sumbangan pendapatan perempuan (%)": v})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.40, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.set_ylim(BAWAH, 29.5)
ax.yaxis.set_major_locator(MultipleLocator(2))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}"))
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Persen (%)")
ax.set_title(f"Lima Provinsi dengan Sumbangan Pendapatan Perempuan Terendah, 2020–{TH[-1]}", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.36)
fig.text(0.01, 0.01, "Sumber: BPS, Sumbangan Pendapatan Perempuan (%). Merah = Kalimantan Timur (KALTIM). KALTARA = Kalimantan Utara, BABEL = Kep. Bangka Belitung. "
         "Sumbu tegak dimulai dari 20.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik2_bar_per_tahun_5_provinsi_sumbangan_pendapatan_terendah.png")

# ---------- Grafik 3: IDG Kaltim vs Indonesia vs target Renstra KemenPPPA ----------
s3 = idg.loc[PROV, TH]
i3 = idg.loc[IND, TH]
tg = [TARGET_IDG[t] for t in TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH, tg, color=ABU_TUA, lw=2.2, marker="s", ms=5)
for t, v in zip(TH, tg):
    ax.annotate(koma(v), (t, v), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=7.5, color=ABU_TUA)
ax.text(TH[-1] + 0.15, tg[-1] - 0.6, "Target\n(Renstra\nKemenPPPA)", color=ABU_TUA, va="top", fontsize=8.5)
ax.plot(TH, i3, color=TEKS2, lw=1.6, ls="--", marker="o", ms=4)
for t, v in zip(TH, i3):
    ax.annotate(koma(v), (t, v), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7.5, color=TEKS2)
ax.text(TH[-1] + 0.15, i3.iloc[-1] + 0.6, "Indonesia", color=TEKS2, va="center", fontsize=8.5)
ax.plot(TH, s3, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x_, y in zip(TH, s3):
    ax.annotate(koma(y), (x_, y), textcoords="offset points", xytext=(0, 9 if x_ == 2023 else -15), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.15, s3.iloc[-1], "Kalimantan\nTimur", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.4)
ax.set_ylim(55, 80)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("IDG")
ax.set_title(f"Indeks Pemberdayaan Gender (IDG) Kalimantan Timur, Indonesia, dan Target, 2020–{TH[-1]}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, Indeks Pemberdayaan Gender (IDG); target: Renstra KemenPPPA 2020–2024 (Permen PPPA No. 6 Tahun 2021, Tabel 4.2)."
         "\nSumbu tegak dimulai dari 55. Sumbangan pendapatan perempuan adalah salah satu dari tiga komponen IDG.", fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_IDG_Kaltim_vs_target_KemenPPPA.png")

# ---------- Excel ----------
RT = f"2020-{TH[-1]}"
tulis("1_line_PDRB_per_kapita_Kaltim_vs_Indonesia.xlsx", pd.DataFrame({
    "Tahun": TH, "PDRB per kapita Kaltim (ribu Rp)": pdrb.loc[PROV, TH].values, "PDRB per kapita Indonesia (ribu Rp)": pdrb.loc[IND, TH].values,
    "Kaltim (juta Rp)": s1.round(2).values, "Indonesia (juta Rp)": i1.round(2).values, "Peringkat Kaltim (dari 34 provinsi 2020-2022, 38 provinsi 2023-2024)": rank_pdrb.values}), [
    f"Grafik 1 (LINE, pembuka): PDRB per kapita Kaltim {RT} selalu peringkat 2 nasional (setelah DKI Jakarta), sekitar 2,7-3,4 kali Indonesia.",
    "Narasi: 'secara ekonomi Kalimantan Timur termasuk provinsi termakmur di Indonesia, TETAPI kenyataannya sumbangan pendapatan perempuan Kaltim selalu yang paling rendah' -> lanjut grafik 2.",
    "JUJUR soal tren: PDRB per kapita Kaltim memuncak 2022 (harga batu bara tinggi) lalu turun 2023-2024 -> tulis 'tetap jauh di atas nasional', BUKAN 'naik terus'.",
    "Satuan asli BPS: ribu rupiah; di grafik dibagi 1.000 menjadi juta rupiah. Harga berlaku (bukan harga konstan).",
    "Sumber: BPS, [Seri 2010] Produk Domestik Regional Bruto per Kapita, harga berlaku.", "Link: " + LINK_PDRB],
    pdrb.loc[PROVS + [IND], TH].reset_index().rename(columns={"index": "Provinsi", "wilayah": "Provinsi"}), "PDRB_kapita_semua_prov")
tulis("2_bar_per_tahun_5_provinsi_sumbangan_pendapatan_terendah.xlsx", pd.DataFrame(baris), [
    f"Grafik 2 (BAR per tahun): 5 provinsi sumbangan pendapatan perempuan TERENDAH tiap tahun {RT}, urut turun; Kaltim merah dan SELALU terendah.",
    "Sumbangan pendapatan perempuan = porsi pendapatan kerja perempuan dari seluruh pendapatan kerja (perempuan + laki-laki), dalam persen. "
    "Indikator BAIK: makin tinggi makin setara (setara sempurna = 50%).",
    f"Kaltim {koma(S.loc[PROV, TH[0]])}-{koma(S.loc[PROV, TH[-1]])}% vs Indonesia {koma(spp.loc[IND, TH].min())}-{koma(spp.loc[IND, TH].max())}%; "
    "selisih Kaltim dengan peringkat 2 terendah sekitar 1,8-2,9 poin (jarak stabil, bukan kebetulan satu tahun).",
    "Data BPS untuk indikator ini baru tersedia sampai 2024 -> rentang grafik 2020-2024 (semua grafik disamakan).",
    "Papua Barat Daya, Papua Selatan, Papua Tengah, Papua Pegunungan baru muncul sejak 2024 (provinsi pemekaran) atau mengikuti data BPS.",
    "Sumber: BPS, Sumbangan Pendapatan Perempuan (%), menurut provinsi.", "Link: " + LINK_SPP],
    spp.loc[PROVS + [IND], TH].round(2).reset_index().rename(columns={"index": "Provinsi", "wilayah": "Provinsi"}), "SPP_semua_provinsi")
tulis("3_line_IDG_Kaltim_vs_target_KemenPPPA.xlsx", pd.DataFrame({
    "Tahun": TH, "IDG Kalimantan Timur": s3.values, "IDG Indonesia": i3.values, "Target IDG (Renstra KemenPPPA)": tg,
    "Selisih Kaltim - target": (s3.values - pd.Series(tg).values).round(2), "Peringkat IDG Kaltim (dari 34/38 provinsi)": rank_idg.values}), [
    f"Grafik 3 (LINE): IDG Kaltim {RT} SELALU di bawah target Renstra KemenPPPA (selisih {koma(min(s3.values - pd.Series(tg).values))} s.d. "
    f"{koma(max(s3.values - pd.Series(tg).values))} poin) dan selalu di bawah Indonesia; Indonesia justru selalu MELAMPAUI target.",
    "Kaitan dengan grafik 2: IDG disusun dari 3 komponen: (1) keterlibatan perempuan di parlemen, (2) perempuan sebagai tenaga profesional, "
    "(3) SUMBANGAN PENDAPATAN PEREMPUAN (Kepmen PPPA No. 130 Tahun 2023 tentang IKU KemenPPPA, hlm. 6-8). IDG adalah Indikator Kinerja Utama KemenPPPA.",
    "Target adalah target NASIONAL (bukan khusus Kaltim), dari Renstra KemenPPPA 2020-2024: Permen PPPA No. 6 Tahun 2021, Tabel 4.2 Matriks Kinerja dan "
    "Kerangka Pendanaan, Indikator Kinerja SS 1 butir b 'Indeks Pemberdayaan Gender (IDG)', hlm. 150 (PDF). Baseline 2019: 75,24.",
    "Sumbangan pendapatan perempuan sendiri TIDAK punya angka target di Renstra KemenPPPA, Kepmen PPPA 130/2023, maupun Renstra DP3A Kaltim 2025-2029 "
    "(yang hanya menargetkan IPG dan IKG) -> karena itu grafik 3 memakai target IDG (indeks induknya).",
    "JUJUR soal tren: IDG Kaltim naik 2020-2023 (65,54 -> 68,96) lalu TURUN tajam 2024 (61,41), kemungkinan karena komposisi DPRD hasil Pemilu 2024 "
    "(komponen parlemen) -> tulis 'selalu di bawah target', BUKAN 'turun terus'.",
    "Di Renstra yang sama juga ada target TPAK perempuan (52,51; 53,13; 53,76; 54,38; 55). TPAK perempuan Kaltim 2020-2024: 47,96; 48,20; 45,17; 46,86; 49,07 "
    "= juga selalu di bawah target (bisa dipakai sebagai kalimat pendukung).",
    "Link Renstra KemenPPPA (Permen PPPA 6/2021, JDIH BPK): " + LINK_RENSTRA, "Link Kepmen PPPA 130/2023: " + LINK_KEPMEN,
    "Sumber IDG: BPS, Indeks Pemberdayaan Gender (IDG) menurut provinsi. Link: " + LINK_IDG],
    idg.loc[PROVS + [IND], TH].round(2).reset_index().rename(columns={"index": "Provinsi", "wilayah": "Provinsi"}), "IDG_semua_provinsi")
print("OK", OUT)
print("SPP Kaltim:", S.loc[PROV].round(2).tolist(), "| IDG Kaltim:", s3.round(2).tolist(), "| Indonesia:", i3.round(2).tolist())

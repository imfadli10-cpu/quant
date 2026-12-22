"""
3 GRAFIK LATAR BELAKANG (tingkat PROVINSI): PEREMPUAN MELAHIRKAN ANAK PERTAMA DI BAWAH 20 TAHUN, KALIMANTAN TENGAH, 2020-2025.
Indikator BURUK (makin tinggi makin buruk) -> masalah = TERTINGGI. Semua angka = angka resmi BPS (tidak dihitung ulang).
  1. Line : Persentase penduduk miskin (Maret) Kalteng vs Indonesia (pembuka: Kalteng termasuk 5-7 provinsi termiskin paling RENDAH)
  2. Bar  : per tahun, 5 provinsi proporsi perempuan pernah kawin 15-49 th yang melahirkan anak lahir hidup pertama < 20 th TERTINGGI
            (Kalteng merah) -> Kalteng SELALU tertinggi 2020-2025
  3. Line : Proporsi perempuan 20-24 th yang kawin sebelum 18 th (perkawinan anak) Kalteng vs Indonesia vs TARGET
            (2020-2024: Renstra KemenPPPA, Permen PPPA 6/2021 Tabel 4.2 hlm. 154; 2025: RPJMN 2025-2029, Lampiran II Perpres 12/2025 hlm. 261)
Data: BPS API var 192 (P0 Maret), 2198 (melahirkan pertama < 20 th, tabel kab/kota yang memuat provinsi), 1360 (perkawinan anak).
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
TH = list(range(2020, 2026))
PROV = "KALIMANTAN TENGAH"
OUT = Path.home() / "Downloads" / "GRAFIK MELAHIRKAN USIA MUDA KALTENG 2020-2025 (TARGET RPJMN RESMI)"
OUT.mkdir(parents=True, exist_ok=True)
TARGET = {2020: 10.19, 2021: 9.80, 2022: 9.44, 2023: 9.08, 2024: 8.74, 2025: 6.45}
SRC_T = {**{t: "Renstra KemenPPPA 2020-2024 (Permen PPPA No. 6 Tahun 2021), Tabel 4.2, Indikator SP 1.2 butir b, hlm. 154 PDF" for t in range(2020, 2025)},
         2025: "RPJMN 2025-2029, Lampiran II Perpres No. 12 Tahun 2025, hlm. 261 (KP 04.17.02, indikator 01; pengampu KemenPPPA)"}
LINK_RENSTRA = "https://peraturan.bpk.go.id/Download/294812/Nomer%206%20Tahun%202021.pdf"
LINK_PMK = "https://kemenkopmk.go.id/tak-tercatat-tak-terlindungi-kemenko-pmk-tekankan-bahaya-sunyi-perkawinan-anak-tanpa-bukti-hukum"
LINK_2198 = "https://www.bps.go.id/id/statistics-table/2/MjE5OCMy/proporsi-perempuan-pernah-kawin-15-49-tahun-yang-melahirkan-anak-lahir-hidup-yang-pertama-kali-berumur-kurang-dari-20-tahun-menurut-kabupaten-kota.html"
LINK_1360 = "https://www.bps.go.id/id/statistics-table/2/MTM2MCMy/proporsi-perempuan-umur-20-24-tahun-yang-berstatus-kawin-atau-berstatus-hidup-bersama-sebelum-umur-18-tahun-menurut-provinsi.html"
LINK_192 = "https://www.bps.go.id/id/statistics-table/2/MTkyIzI%3D/persentase-penduduk-miskin--p0--menurut-provinsi-dan-daerah.html"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
koma = lambda x, n=2: f"{x:.{n}f}".replace(".", ",")
nm = lambda w: w.title().replace("Dki", "DKI").replace("Di ", "DI ")
SINGKAT = {"KALIMANTAN TENGAH": "KALTENG", "KALIMANTAN BARAT": "KALBAR", "SULAWESI BARAT": "SULBAR", "SULAWESI TENGAH": "SULTENG",
           "NUSA TENGGARA BARAT": "NTB", "KEP. BANGKA BELITUNG": "BABEL", "SULAWESI TENGGARA": "SULTRA", "KALIMANTAN SELATAN": "KALSEL",
           "PAPUA SELATAN": "PAPUA SEL.", "PAPUA BARAT DAYA": "PAPUA BRT DAYA", "PAPUA PEGUNUNGAN": "PAPUA PEG."}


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
p0 = num(tabel(192, lambda s: s == "Jumlah", lambda s: s.startswith("Semester 1"), TH))
lhr = num(tabel(2198, lambda s: True, lambda s: s == "Tahun", TH)).rename(index={"D I YOGYAKARTA": "DI YOGYAKARTA", "KEPULAUAN RIAU": "KEP. RIAU"})
kwn = num(tabel(1360, lambda s: True, lambda s: s == "Tahun", TH))
IND = "INDONESIA"
PROVS = [i for i in p0.index if i.isupper() and i != IND]
assert len(PROVS) == 38, len(PROVS)
for t_ in (lhr, kwn):
    assert all(p in t_.index for p in PROVS)
L = lhr.loc[PROVS, TH]
assert all(L[t].idxmax() == PROV for t in TH), "Kalteng tidak selalu tertinggi"
rank_p0 = p0.loc[PROVS, TH].rank().loc[PROV].astype(int)            # 1 = paling rendah
n_p0 = p0.loc[PROVS, TH].notna().sum()
rank_kwn = kwn.loc[PROVS, TH].rank(ascending=False).loc[PROV].astype(int)
print("peringkat kemiskinan terendah Kalteng:", rank_p0.tolist(), "dari", n_p0.tolist())

# ---------- Grafik 1: P0 Kalteng vs Indonesia ----------
s1, i1 = p0.loc[PROV, TH], p0.loc[IND, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH, i1, color=ABU_TUA, lw=2.2, marker="s", ms=6, markeredgecolor="white", markeredgewidth=1.2)
ax.plot(TH, s1, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, s1, i1):
    ax.annotate(koma(a), (x, a), textcoords="offset points", xytext=(0, -16), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
    ax.annotate(koma(b), (x, b), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS2, fontweight="bold")
ax.text(TH[-1] + 0.25, s1.iloc[-1], "Kalimantan\nTengah", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.25, i1.iloc[-1], "Indonesia", color=TEKS2, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3)
ax.set_ylim(0, 12)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(2))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Persen (%)")
ax.set_title(f"Persentase Penduduk Miskin (Maret), Kalimantan Tengah dan Indonesia, 2020–{TH[-1]}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, Persentase Penduduk Miskin (P0) Menurut Provinsi dan Daerah (Perkotaan+Perdesaan), Semester 1 (Maret)."
         f"\nKalimantan Tengah termasuk provinsi dengan kemiskinan terendah: peringkat {rank_p0.min()}–{rank_p0.max()} terendah dari 34–38 provinsi.",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_line_kemiskinan_Kalteng_vs_Indonesia.png")

# ---------- Grafik 2: 5 provinsi tertinggi melahirkan pertama < 20 th ----------
fig, ax = plt.subplots(figsize=(17, 5))
x, ticks, labels, tengah, baris = 0, [], [], [], []
BAWAH = 0.20
for t in TH:
    top5 = L[t].dropna().sort_values(ascending=False).head(5).sort_values()          # TERTINGGI paling kanan
    awal = x
    for p, v in top5.items():
        ax.bar(x, v - BAWAH, bottom=BAWAH, color=MERAH if p == PROV else BIRU, width=0.55)
        ax.text(x, v + 0.002, koma(v, 3), ha="center", fontsize=8.5 if p == PROV else 6.5, color=TEKS, fontweight="bold" if p == PROV else "normal")
        ticks.append(x)
        labels.append(SINGKAT.get(p.upper(), p.upper()))
        baris.append({"Tahun": t, "Provinsi": nm(p), "Proporsi melahirkan anak pertama < 20 tahun": v})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.36, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.set_ylim(BAWAH, 0.40)
ax.yaxis.set_major_locator(MultipleLocator(0.05))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: koma(v, 2)))
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Proporsi")
ax.set_title(f"Lima Provinsi dengan Proporsi Perempuan yang Melahirkan Anak Pertama di Bawah Umur 20 Tahun Tertinggi, 2020–{TH[-1]}",
             loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.34)
fig.text(0.01, 0.01, "Sumber: BPS, Proporsi Perempuan Pernah Kawin 15-49 Tahun yang Melahirkan Anak Lahir Hidup yang Pertama Kali Berumur Kurang dari 20 Tahun. "
         "Merah = Kalimantan Tengah (KALTENG). Sumbu tegak dimulai dari 0,20.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik2_bar_per_tahun_5_provinsi_melahirkan_usia_muda_tertinggi.png")

# ---------- Grafik 3: perkawinan anak Kalteng vs Indonesia vs target ----------
s3, i3 = kwn.loc[PROV, TH], kwn.loc[IND, TH]
tg = [TARGET[t] for t in TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH[:5], tg[:5], color=ABU_TUA, lw=2.2, marker="s", ms=5)
ax.plot(TH[4:], tg[4:], color=ABU_TUA, lw=1.6, ls=":", marker="s", ms=5)
for t, v in zip(TH, tg):
    ax.annotate(koma(v), (t, v), textcoords="offset points", xytext=(0, -15) if t == 2025 else (-7, 5), ha="center" if t == 2025 else "right", fontsize=7.5, color=ABU_TUA)
ax.text(TH[0] - 0.4, 2.2, "Target nasional: 2020–2024 Renstra KemenPPPA; 2025 RPJMN 2025–2029", fontsize=7.8, color=ABU_TUA)
ax.plot(TH, i3, color=TEKS2, lw=1.6, ls="--", marker="o", ms=4)
for t, v in zip(TH, i3):
    ax.annotate(koma(v), (t, v), textcoords="offset points", xytext=(0, -14), ha="center", fontsize=7.2, color=TEKS2)
ax.text(TH[-1] + 0.3, i3.iloc[-1] - 0.3, "Indonesia", color=TEKS2, va="center", fontsize=8.5)
ax.plot(TH, s3, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x_, y in zip(TH, s3):
    ax.annotate(koma(y), (x_, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.3, s3.iloc[-1] + 0.5, "Kalimantan\nTengah", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.4)
ax.set_ylim(0, 18)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(2))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Persen (%)")
ax.set_title(f"Perkawinan Anak di Kalimantan Tengah, Indonesia, dan Target, 2020–{TH[-1]}", loc="left", fontsize=10.5, color=TEKS, pad=12)
ax.text(TH[-1] + 0.3, tg[-1] + 0.4, "Target", color=ABU_TUA, va="center", fontsize=8.5)
fig.text(0.01, -0.02, "Sumber: BPS, Proporsi Perempuan Umur 20-24 Tahun yang Berstatus Kawin atau Hidup Bersama Sebelum Umur 18 Tahun menurut Provinsi;"
         "\ntarget: Renstra KemenPPPA 2020–2024 (Permen PPPA No. 6/2021, Tabel 4.2) dan RPJMN 2025–2029 (Lampiran II Perpres No. 12/2025).",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_perkawinan_anak_Kalteng_vs_target.png")

# ---------- Excel ----------
RT = f"2020-{TH[-1]}"
tulis("1_line_kemiskinan_Kalteng_vs_Indonesia.xlsx", pd.DataFrame({"Tahun": TH, "P0 Kalteng (%)": s1.values, "P0 Indonesia (%)": i1.values,
      "Peringkat terendah Kalteng": rank_p0.values, "Jumlah provinsi": n_p0.values}), [
    f"Grafik 1 (LINE, pembuka): kemiskinan Kalteng {RT} hanya sekitar 5% (Indonesia 8,5–10,1%), termasuk 5–7 provinsi dengan kemiskinan TERENDAH.",
    "Narasi: 'kesejahteraan Kalteng tergolong baik (kemiskinan termasuk paling rendah), TETAPI kenyataannya proporsi perempuan yang melahirkan anak "
    "pertama di bawah 20 tahun di Kalteng selalu yang paling tinggi di Indonesia' -> lanjut grafik 2.",
    "Sumber: BPS, Persentase Penduduk Miskin (P0) Menurut Provinsi dan Daerah, Perkotaan+Perdesaan, Semester 1 (Maret).", "Link: " + LINK_192],
    p0.loc[PROVS + [IND], TH].reset_index().rename(columns={"index": "Provinsi", "wilayah": "Provinsi"}), "P0_Maret_semua_prov")
tulis("2_bar_per_tahun_5_provinsi_melahirkan_usia_muda_tertinggi.xlsx", pd.DataFrame(baris), [
    f"Grafik 2 (BAR per tahun): 5 provinsi dengan proporsi TERTINGGI tiap tahun {RT}, urut naik; Kalteng merah dan SELALU tertinggi.",
    "Indikator: proporsi perempuan pernah kawin umur 15-49 tahun yang melahirkan anak lahir hidup PERTAMA kali pada umur kurang dari 20 tahun. "
    "Indikator BURUK: makin tinggi makin banyak kehamilan/kelahiran usia remaja (risiko kesehatan ibu-bayi, putus sekolah, stunting).",
    f"Kalteng {koma(L.loc[PROV].min(), 3)}–{koma(L.loc[PROV].max(), 3)} (sekitar 37 dari 100 perempuan pernah kawin), Indonesia {koma(lhr.loc[IND, TH].min(), 3)}–"
    f"{koma(lhr.loc[IND, TH].max(), 3)}. Angka asli BPS dalam bentuk PROPORSI (0–1), tidak diubah.",
    "Tabel BPS ini juga memuat data per KABUPATEN/KOTA (14 kab/kota Kalteng, 2020–2025 lengkap) -> bisa jadi variabel Y regresi panel.",
    "Sumber: BPS, tabel var 2198 (tabel kab/kota yang juga memuat baris provinsi & Indonesia).", "Link: " + LINK_2198],
    lhr.loc[PROVS + [IND], TH].reset_index().rename(columns={"index": "Provinsi", "wilayah": "Provinsi"}), "semua_provinsi")
tulis("3_line_perkawinan_anak_Kalteng_vs_target.xlsx", pd.DataFrame({
    "Tahun": TH, "Perkawinan anak Kalteng (%)": s3.values, "Perkawinan anak Indonesia (%)": i3.values, "Target nasional (%)": tg,
    "Kalteng di atas target?": ["YA" if a > b else "TIDAK" for a, b in zip(s3.values, tg)], "Peringkat Kalteng (1 = tertinggi)": rank_kwn.values,
    "Sumber target": [SRC_T[t] for t in TH]}), [
    f"Grafik 3 (LINE): perkawinan anak Kalteng {RT} SELALU di atas target nasional dan selalu di atas Indonesia (peringkat {rank_kwn.min()}–{rank_kwn.max()} tertinggi).",
    "Kaitan dengan grafik 2: perkawinan sebelum 18 tahun adalah jalur utama kelahiran anak pertama di bawah 20 tahun. Indikator perkawinan anak "
    "punya TARGET RESMI, sedangkan indikator grafik 2 tidak punya target sendiri -> grafik 3 memakai target perkawinan anak.",
    "Target 2020–2024: Renstra KemenPPPA 2020–2024 (Permen PPPA No. 6 Tahun 2021), Tabel 4.2 Matriks Kinerja, SP 1.2 'Meningkatnya pemenuhan hak anak', "
    "indikator b '% perempuan usia 20-24 tahun yang menikah sebelum usia 18 tahun', hlm. 154 PDF: 10,19; 9,80; 9,44; 9,08; 8,74 (baseline 2019: 10,82).",
    "Target 2025 (6,45%): RPJMN 2025–2029, Lampiran II Perpres No. 12 Tahun 2025, hlm. 261, KP 04.17.02 'Perlindungan Anak dari Tindak Kekerasan, Eksploitasi, Penelantaran, Perkawinan Anak dan Perlakuan Salah Lainnya', indikator 01 'Proporsi perempuan umur 20-24 tahun yang menikah sebelum 18 tahun': baseline 6,92 (2023), target 2025 6,45, target 2029 5,03; pengampu Kementerian PPPA. (Angka 5,61% yang beredar di berita Kemenko PMK TIDAK sesuai dokumen resmi.)",
    "JUJUR soal tren: perkawinan anak Kalteng TURUN tiap tahun (16,35 -> 8,53), tetapi tetap di atas target dan di atas Indonesia. Tulis 'menurun namun "
    "selalu belum mencapai target', BUKAN 'memburuk'.",
    "Link Renstra KemenPPPA: " + LINK_RENSTRA, "Dokumen RPJMN 2025-2029: Perpres No. 12 Tahun 2025, Lampiran II (file diunduh dari JDIH resmi).",
    "Sumber data: BPS, Proporsi Perempuan Umur 20-24 Tahun yang Berstatus Kawin atau Berstatus Hidup Bersama Sebelum Umur 18 Tahun Menurut Provinsi. Link: " + LINK_1360],
    kwn.loc[PROVS + [IND], TH].reset_index().rename(columns={"index": "Provinsi", "wilayah": "Provinsi"}), "semua_provinsi")
print("OK", OUT)
print("Kalteng lahir<20:", L.loc[PROV].tolist(), "| kawin anak:", s3.tolist(), "| P0:", s1.tolist())

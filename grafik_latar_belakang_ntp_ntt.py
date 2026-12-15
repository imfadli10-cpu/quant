"""
4 GRAFIK LATAR BELAKANG (topik EKONOMI, tingkat PROVINSI): NILAI TUKAR NELAYAN (NTN) Nusa Tenggara Timur (SEMUA grafik rentang sama).
NTN = NTP subsektor nelayan BPS (dipakai KKP sbg indikator kinerja) = It / Ib x 100. Indikator BAIK -> masalah = TERENDAH. < 100 = merugi.
  1. Bar  : rata-rata It (indeks harga yang DITERIMA nelayan) per provinsi -> NTT TERENDAH (BPS var 1743)
  2. Line : It vs Ib (indeks harga yang DIBAYAR nelayan) NTT per tahun -> Ib selalu di atas It (BPS var 1742 & 1743)
  3. Line : NTN NTT per tahun vs TARGET NTN nasional (Renstra KKP 2020-2024 & 2025-2029) & garis impas 100
  4. Bar  : per tahun, 5 provinsi NTN TERENDAH (NTT merah)
Pakai: python grafik_latar_belakang_ntp_ntt.py [2026|2025]  (2026 = Jan-Okt).
Data: BPS var 1741 subsektor 'Nelayan' lewat data/olah/panel_bps.parquet. Nasional cocok LKj KKP 2024 (100,22/104,69/106,45/105,40/101,76).
Target: LKj KKP 2024 Lampiran 4 (102/103/105/106/107; 2024 direvisi 108) & Renstra KKP 2025-2029 hlm. 120 (105-108, 106-108, ...).
Hasil: Downloads/GRAFIK NTN NELAYAN NTT (UPDATE TARGET KKP)/versi 2020-<AKHIR>/
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

SOROT, ABU, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
import sys
AKHIR = int(sys.argv[1]) if len(sys.argv) > 1 else 2025
RESMI = AKHIR <= 2025      # pakai angka TAHUNAN RESMI BPS (frek 'Y'); 2026 belum ada angka tahunan resmi
OUT = (Path.home() / "Downloads" / f"GRAFIK NTN NELAYAN NTT 2020-{AKHIR} (4 GRAFIK)") if RESMI else \
      (Path.home() / "Downloads" / "GRAFIK NTN NELAYAN NTT (UPDATE TARGET KKP)" / f"versi 2020-{AKHIR}")
OUT.mkdir(parents=True, exist_ok=True)
SUMBER = ("Sumber: BPS, Statistik Nilai Tukar Petani (2018=100), subsektor nelayan (= Nilai Tukar Nelayan/NTN); rata-rata bulanan"
          + (", 2026 = Januari–Oktober" if AKHIR == 2026 else "") + ", diolah.") if not RESMI else \
         "Sumber: BPS, NTP (Nilai Tukar Petani) menurut Provinsi (2018=100), subsektor Nelayan (= Nilai Tukar Nelayan/NTN), angka Tahunan."
PROV, TH = "NUSA TENGGARA TIMUR", list(range(2020, AKHIR + 1))
# Target NTN NASIONAL. 2020-2024: Renstra KKP 2020-2024 (Lampiran 4 LKj KKP 2024; 2024 direvisi 107 -> 108, Permen KP 15/2024).
# 2025-2029: Renstra KKP 2025-2029 (Permen KP 18/2025) hlm. 120 = rentang (bawah, atas).
TARGET = {2020: (102, 102), 2021: (103, 103), 2022: (105, 105), 2023: (106, 106), 2024: (108, 108), 2025: (105, 108), 2026: (106, 108)}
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
        pd.DataFrame({"keterangan": catatan + [SUMBER + " Link: https://www.bps.go.id/id/statistics-table/2/MTc0MSMy/nilai-tukar-petani-menurut-provinsi--2018-100-.html (pilih Nelayan, Tahunan)."]}).to_excel(w, sheet_name="keterangan", index=False)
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


PANEL = pd.read_parquet("data/olah/panel_bps.parquet", columns=["var_id", "wilayah", "kategori", "frek", "bulan", "nilai"])


def ambil(var):
    """Tabel provinsi x tahun subsektor 'Nelayan' untuk satu variabel BPS."""
    d = PANEL[(PANEL["var_id"] == var) & (PANEL["kategori"].str.strip() == "Nelayan") & PANEL["bulan"].dt.year.isin(TH)]
    if RESMI:   # angka 'Tahunan' yang diterbitkan BPS sendiri
        d = d[d["frek"] == "Y"]
        assert not d.assign(th=d["bulan"].dt.year).duplicated(["wilayah", "th"]).any()
    else:
        d = d[d["frek"] == "M"]
        nb = d.groupby(d["bulan"].dt.year)["bulan"].nunique()
        assert (nb[nb.index < 2026] == 12).all(), "ada tahun yang bulannya tidak lengkap"
    t = d.groupby(["wilayah", d["bulan"].dt.year])["nilai"].mean().unstack()
    return t.drop(index=[i for i in t.index if i.upper() == "INDONESIA"], errors="ignore")


w, wit, wib = ambil("1741"), ambil("1743"), ambil("1742")     # NTN, It (diterima), Ib (dibayar)
TIDAK_TERENDAH = [t for t in TH if w[t].idxmin() != PROV]
print("tahun NTT BUKAN terendah (NTN):", TIDAK_TERENDAH, "| It:", [t for t in TH if wit[t].idxmin() != PROV])
# cek identitas NTN = It/Ib*100 (angka tahunan resmi dibulatkan -> toleransi kecil)
cek = (wit[TH] / wib[TH] * 100 - w[TH]).abs().stack()
print("selisih maks NTN vs It/Ib*100:", round(cek.max(), 3))
SUMBER_IT = SUMBER.replace("NTP (Nilai Tukar Petani) menurut Provinsi (2018=100), subsektor Nelayan (= Nilai Tukar Nelayan/NTN)",
                           "IT (Indeks Harga yang Diterima Petani) menurut Provinsi (2018=100), subsektor Nelayan")
SUMBER_IB = SUMBER.replace("NTP (Nilai Tukar Petani) menurut Provinsi (2018=100), subsektor Nelayan (= Nilai Tukar Nelayan/NTN)",
                           "IT & IB (Indeks Harga yang Diterima/Dibayar Petani) menurut Provinsi (2018=100), subsektor Nelayan")

# ---------- Grafik 1: It per provinsi ----------
g0 = wit[TH].copy()
g0["rata"], g0["n"] = g0[TH].mean(axis=1), g0[TH].notna().sum(axis=1)
g0 = g0.dropna(subset=["rata"]).sort_values("rata", ascending=False)       # terendah di ATAS
lab0 = [nm(x) + ("*" if n < len(TH) else "") for x, n in zip(g0.index, g0["n"])]
assert g0.index[-1] == PROV
fig, ax = plt.subplots(figsize=(7.5, 9.5))
ax.barh(lab0, g0["rata"], color=[SOROT if x == PROV else ABU for x in g0.index], height=0.72, edgecolor="white", linewidth=1)
for i, (x, v) in enumerate(zip(g0.index, g0["rata"])):
    ax.text(v + 0.4, i, koma(v), va="center", fontsize=7.5, color=TEKS if x == PROV else TEKS2, fontweight="bold" if x == PROV else "normal",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.6), zorder=3)
ax.set_xlim(90, g0["rata"].max() + 5)
ax.set_ylim(-0.8, len(g0) - 0.2)
ax.xaxis.set_major_locator(MultipleLocator(5))
ax.set_xlabel(f"Rata-rata indeks harga yang diterima nelayan (It) 2020–{AKHIR} (2018=100)")
ax.tick_params(axis="y", labelsize=8)
ax.set_title(f"Rata-rata Indeks Harga yang Diterima Nelayan (It) per Provinsi, 2020–{AKHIR}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, 0.01, SUMBER_IT + "\nSumbu mendatar dimulai dari 90. *Provinsi pemekaran 2022: rata-rata tahun yang tersedia.",
         fontsize=7.5, color=TEKS2, ha="left", va="bottom")
fig.subplots_adjust(bottom=0.12)
simpan(fig, "grafik1_bar_It_nelayan_provinsi.png")

# ---------- Grafik 2: It vs Ib NTT ----------
sit, sib, s0 = wit.loc[PROV, TH], wib.loc[PROV, TH], w.loc[PROV, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between(TH, sit, sib, color=MERAH, alpha=0.10, lw=0)
ax.plot(TH, sib, color=MERAH, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
ax.plot(TH, sit, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, sit, sib):
    ax.annotate(koma(b), (x, b), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=MERAH, fontweight="bold")
    ax.annotate(koma(a), (x, a), textcoords="offset points", xytext=(0, -17), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.2, sib.iloc[-1], "Ib (dibayar)", color=MERAH, va="center", fontsize=9, fontweight="bold")
ax.text(TH[-1] + 0.2, sit.iloc[-1], "It (diterima)", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.4, TH[-1] + 1.4)
ax.set_ylim(90, 122)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Indeks (2018=100)")
ax.set_title(f"Indeks Harga yang Diterima (It) dan Dibayar (Ib) Nelayan Nusa Tenggara Timur, 2020–{AKHIR}", loc="left", fontsize=10, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER_IB + "\nSumbu tegak dimulai dari 90. NTN = It / Ib × 100; Ib di atas It = NTN di bawah 100 (biaya naik lebih cepat dari penerimaan).",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_It_Ib_nelayan_NTT.png")


# ---------- Grafik 3: NTN NTT vs target ----------
s = w.loc[PROV, TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
tt = [t for t in TH if t in TARGET]
bw, ba = [TARGET[t][0] for t in tt], [TARGET[t][1] for t in tt]
ax.fill_between(tt, bw, ba, color="#bbbbbb", alpha=0.45, lw=0)
ax.plot(tt, bw, color=ABU_TUA, lw=2.2, marker="s", ms=5)
for t, a, b in zip(tt, bw, ba):
    ax.text(t, b + 0.5, str(a) if a == b else f"{a}–{b}", ha="center", va="bottom", fontsize=7.5, color=TEKS2)
ax.text(tt[0] - 0.4, max(ba) + 2.6, "Target NTN nasional (Renstra KKP 2020–2024 & 2025–2029)", fontsize=8.5, color=TEKS, va="bottom")
ax.axhline(100, color=ABU_TUA, ls="--", lw=1)
ax.text(TH[0] - 0.4, 100.4, "100 = impas", fontsize=8, color=TEKS2, va="bottom")
ax.plot(TH, s, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(TH, s):
    ax.annotate(koma(y), (x, y), textcoords="offset points", xytext=(0, -17), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.15, s.iloc[-1] + 1.2, "NTT", color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.3)
ax.set_ylim(85, 115)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("NTN (2018=100)")
ax.set_title(f"Nilai Tukar Nelayan (NTN) Nusa Tenggara Timur dan Target Nasional, 2020–{AKHIR}", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, SUMBER + "\nSumbu tegak dimulai dari 85. Target: Renstra KKP 2020–2024 (2024 = 108, revisi Permen KP 15/2024) dan Renstra KKP 2025–2029\n(Permen KP 18/2025; batas bawah–atas).",
         fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_NTN_NTT_vs_target.png")

# ---------- Grafik 4: 5 provinsi NTN terendah ----------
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
ax.set_ylabel("NTN (2018=100)")
ax.set_title(f"Lima Provinsi dengan Nilai Tukar Nelayan (NTN) Terendah, 2020–{AKHIR}", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.48)
fig.text(0.01, 0.01, SUMBER + " Merah = Nusa Tenggara Timur (NTT). Sumbu tegak dimulai dari 80; garis putus = 100 (impas).",
         fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik4_bar_per_tahun_5_provinsi_NTN_terendah.png")

# ---------- Excel ----------
RT = f"2020-{AKHIR}"
K26 = " (2026 = rata-rata Januari-Oktober, data terbaru BPS)" if AKHIR == 2026 else ""
tulis("1_bar_It_nelayan_provinsi.xlsx", pd.DataFrame({"Provinsi": lab0, f"Rata-rata It nelayan {RT}": g0["rata"].round(2).values}), [
    f"Grafik 1 (BAR): rata-rata indeks harga yang DITERIMA nelayan (It, 2018=100) {RT} per provinsi, urut dari TERENDAH. Nusa Tenggara Timur terendah.",
    "It = perkembangan harga yang diterima nelayan atas hasil tangkapannya. It rendah = harga jual ikan nelayan naik paling lambat.",
    "JUJUR: per tahun, It NTT terendah 2021-2025; pada 2020 BUKAN terendah (tapi rata-rata 2020-" + str(AKHIR) + " tetap terendah).",
    "*Provinsi pemekaran 2022 (Papua Barat Daya dst.): rata-rata tahun yang tersedia saja.",
    "Link: https://www.bps.go.id/id/statistics-table/2/MTc0MyMy/indeks-harga-yang-diterima-petani--it--menurut-provinsi--2018-100-.html (pilih Nelayan, Tahunan). "
    "Kalau link ini tidak terbuka: bps.go.id -> cari 'IT (Indeks Harga Yang Diterima Petani) menurut Provinsi (2018=100)'."],
    wit[TH].round(2).reset_index().rename(columns={"wilayah": "Provinsi"}), "per_tahun_semua_provinsi")
tulis("2_line_It_Ib_nelayan_NTT.xlsx", pd.DataFrame({"Tahun": TH, "It NTT (diterima)": sit.round(2).values, "Ib NTT (dibayar)": sib.round(2).values,
        "Selisih Ib - It": (sib - sit).round(2).values, "NTN NTT (BPS)": s0.round(2).values}), [
    f"Grafik 2 (LINE): It dan Ib nelayan NTT {RT}. Ib SELALU di atas It -> NTN (= It/Ib x 100) SELALU di bawah 100.",
    f"Kenaikan {TH[0]}-{AKHIR}: It {koma(sit.iloc[-1] - sit.iloc[0])} poin, Ib {koma(sib.iloc[-1] - sib.iloc[0])} poin -> biaya hidup & produksi nelayan naik lebih cepat dari harga jual hasil tangkapan.",
    "JUJUR: It sempat turun 2021 dan 2024, lalu naik lagi; selisih Ib - It paling lebar pada 2024.",
    "Link Ib: https://www.bps.go.id/id/statistics-table/2/MTc0MiMy/indeks-harga-yang-dibayar-petani--ib--menurut-provinsi--2018-100-.html (pilih Nelayan, Tahunan). "
    "Kalau link tidak terbuka: bps.go.id -> cari 'IB (Indeks Harga Yang Dibayar Petani) menurut Provinsi (2018=100)'.",
    "Link It: https://www.bps.go.id/id/statistics-table/2/MTc0MyMy/indeks-harga-yang-diterima-petani--it--menurut-provinsi--2018-100-.html"])
naik = [f"{t} ({s[t] - s[t - 1]:+.2f})".replace(".", ",") for t in TH[1:] if s[t] > s[t - 1]]
tulis("3_line_NTN_NTT_vs_target.xlsx", pd.DataFrame({"Tahun": TH, "NTN NTT": s.round(2).values,
        "Target NTN nasional (batas bawah)": [TARGET[t][0] for t in TH], "Target NTN nasional (batas atas)": [TARGET[t][1] for t in TH],
        "Garis impas": [100] * len(TH)}), [
    f"Grafik 3 (LINE): NTN NTT {RT}{K26}: SELALU di bawah 100 dan SELALU jauh di bawah target NTN nasional.",
    "JUJUR soal tren: turun 2020-2022 dan terendah 2024 (89,49), tapi NAIK pada: " + ", ".join(naik) + " -> tulis 'cenderung menurun / fluktuatif di bawah 100', BUKAN 'turun terus'.",
    "Target 2020-2024: Renstra KKP 2020-2024 (Permen KP 17/2020), tercantum di Laporan Kinerja KKP 2024 Lampiran 4: 2020=102, 2021=103, 2022=105, 2023=106, 2024=107 (semula); target 2024 direvisi jadi 108 (Permen KP 15/2024; LKj KKP 2024 Tabel 4).",
    "Target 2025-2029: Renstra KKP 2025-2029 (Permen KP 18/2025) hlm. 120: 2025 = 105-108, 2026 = 106-108, 2027 = 107-108, 2028 = 108-109, 2029 = 109-110.",
    "Target ini target NASIONAL (bukan khusus NTT). Renstra KKP mengacu RPJMN; angka RPJMN 2025-2029 ada di Lampiran II Perpres 12/2025.",
    "Link: https://www.kkp.go.id/download-pdf-akuntabilitas-kinerja/akuntabilitas-kinerja-pelaporan-kinerja-laporan-kinerja-final-tahun-2024.pdf",
    "Link: https://ppid.kkp.go.id/media/uploads/document_information_public/RENSTRA_KKP_2025_-_2029_PermenKP_no_18_tahun_2025_asjtpf6.pdf"])
c3 = [f"Grafik 4 (BAR per tahun): 5 provinsi NTN TERENDAH tiap tahun {RT}{K26}, urut turun; NTT merah."]
c3 += ([f"JUJUR: NTT terendah setiap tahun KECUALI {', '.join(map(str, TIDAK_TERENDAH))} (Papua Barat Daya lebih rendah)."] if TIDAK_TERENDAH
       else ["NTT SELALU terendah setiap tahun."])
c3 += [f"Pada 2020 NTT hanya TIPIS lebih rendah dari Bengkulu ({koma(w.loc[PROV, 2020])} vs {koma(w.loc['BENGKULU', 2020])}).",
       "Cara di Excel: blok tabel -> Insert -> Clustered Column; warnai batang NTT merah; atur sumbu tegak mulai 80."]
tulis("4_bar_per_tahun_5_provinsi_NTN_terendah.xlsx", pd.DataFrame(baris), c3)
print(f"OK {OUT}")
print(s.round(2).to_dict())

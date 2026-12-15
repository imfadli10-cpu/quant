"""
3 GRAFIK LATAR BELAKANG (topik EKONOMI, tingkat PROVINSI): NILAI TUKAR NELAYAN (NTN) Nusa Tenggara Timur (SEMUA grafik rentang sama).
NTN = NTP subsektor nelayan BPS (dipakai KKP sbg indikator kinerja) = It / Ib x 100. Indikator BAIK -> masalah = TERENDAH. < 100 = merugi.
  1. Line : NTP gabungan NTT vs NTN NTT (pembuka: NTP membaik & tembus 100, nelayan tertinggal)
  2. Line : NTN NTT per tahun vs TARGET NTN nasional (Renstra KKP 2020-2024 & 2025-2029) & garis impas 100
  3. Bar  : per tahun, 5 provinsi NTN TERENDAH (NTT merah)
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
OUT = (Path.home() / "Downloads" / f"GRAFIK NTN NELAYAN NTT 2020-{AKHIR} (3 GRAFIK)") if RESMI else \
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


def ambil(var, kat="Nelayan"):
    """Tabel provinsi x tahun satu subsektor (bawaan 'Nelayan'; 'Petani' = NTP gabungan) untuk satu variabel BPS."""
    d = PANEL[(PANEL["var_id"] == var) & (PANEL["kategori"].str.strip() == kat) & PANEL["bulan"].dt.year.isin(TH)]
    if RESMI:   # angka 'Tahunan' yang diterbitkan BPS sendiri
        d = d[d["frek"] == "Y"]
        assert not d.assign(th=d["bulan"].dt.year).duplicated(["wilayah", "th"]).any()
    else:
        d = d[d["frek"] == "M"]
        nb = d.groupby(d["bulan"].dt.year)["bulan"].nunique()
        assert (nb[nb.index < 2026] == 12).all(), "ada tahun yang bulannya tidak lengkap"
    t = d.groupby(["wilayah", d["bulan"].dt.year])["nilai"].mean().unstack()
    return t.drop(index=[i for i in t.index if i.upper() == "INDONESIA"], errors="ignore")


w, wntp = ambil("1741"), ambil("1741", "Petani")     # NTN (subsektor nelayan) & NTP gabungan semua subsektor
TIDAK_TERENDAH = [t for t in TH if w[t].idxmin() != PROV]
print("tahun NTT BUKAN terendah (NTN):", TIDAK_TERENDAH)

# ---------- Grafik 1: NTP gabungan NTT vs NTN NTT ----------
sp, s0 = wntp.loc[PROV, TH], w.loc[PROV, TH]
assert (sp > s0).all(), "NTP NTT tidak selalu di atas NTN"
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.fill_between(TH, s0, sp, color=SOROT, alpha=0.08, lw=0)
ax.hlines(100, TH[0] - 0.5, TH[-1] + 0.2, color=ABU_TUA, ls="--", lw=1)
ax.text(TH[0] - 0.4, 100.3, "100 = impas", fontsize=8, color=TEKS2, va="bottom")
ax.plot(TH, sp, color=ABU_TUA, lw=2.4, marker="s", ms=6, markeredgecolor="white", markeredgewidth=1.2)
ax.plot(TH, s0, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, a, b in zip(TH, s0, sp):
    ax.annotate(koma(b), (x, b), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS2, fontweight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    ax.annotate(koma(a), (x, a), textcoords="offset points", xytext=(0, -17), ha="center", fontsize=8.5, color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.32, sp.iloc[-1], "NTP NTT\n(semua subsektor)", color=TEKS2, va="center", fontsize=8.5, fontweight="bold")
ax.text(TH[-1] + 0.32, s0.iloc[-1], "NTN NTT\n(nelayan)", color=SOROT, va="center", fontsize=8.5, fontweight="bold")
ax.set_xlim(TH[0] - 0.5, TH[-1] + 1.6)
ax.set_ylim(85, 105)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(5))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Indeks (2018=100)")
ax.set_title(f"Nilai Tukar Petani (NTP) dan Nilai Tukar Nelayan (NTN) Nusa Tenggara Timur, 2020–{AKHIR}", loc="left", fontsize=10, color=TEKS, pad=12)
fig.text(0.01, -0.02, "Sumber: BPS, NTP (Nilai Tukar Petani) menurut Provinsi (2018=100), subsektor Petani (gabungan) dan Nelayan (= NTN), angka Tahunan."
         "\nSumbu tegak dimulai dari 85; garis putus = 100 (impas).", fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik1_line_NTP_vs_NTN_NTT.png")

# ---------- Grafik 2: NTN NTT vs target ----------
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
simpan(fig, "grafik2_line_NTN_NTT_vs_target.png")

# ---------- Grafik 3: 5 provinsi NTN terendah ----------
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
simpan(fig, "grafik3_bar_per_tahun_5_provinsi_NTN_terendah.png")

# ---------- Excel ----------
RT = f"2020-{AKHIR}"
K26 = " (2026 = rata-rata Januari-Oktober, data terbaru BPS)" if AKHIR == 2026 else ""
tulis("1_line_NTP_vs_NTN_NTT.xlsx", pd.DataFrame({"Tahun": TH, "NTP NTT (gabungan semua subsektor)": sp.round(2).values,
        "NTN NTT (subsektor nelayan)": s0.round(2).values, "Selisih NTP - NTN": (sp - s0).round(2).values, "Garis impas": [100] * len(TH)}), [
    f"Grafik 1 (LINE, pembuka): NTP gabungan NTT vs NTN NTT {RT}. NTP NTT membaik dan TEMBUS 100 pada {AKHIR} ({koma(sp.iloc[-1])}), "
    f"sedangkan NTN NTT SELALU di bawah 100 dan SELALU di bawah NTP NTT; selisih melebar dari {koma(sp.iloc[0] - s0.iloc[0])} poin ({TH[0]}) ke {koma(sp.iloc[-1] - s0.iloc[-1])} poin ({AKHIR}).",
    "JUJUR: NTP NTT sempat turun tipis pada 2021 (95,93 -> 95,22), lalu naik terus. Dibanding provinsi lain, NTP gabungan NTT juga termasuk rendah (terendah 2022-2024) -> narasikan sebagai 'membaik', bukan 'tinggi'.",
    "NTP gabungan = kolom subsektor 'Petani' di tabel BPS yang sama (gabungan semua subsektor termasuk perikanan)."])
naik = [f"{t} ({s[t] - s[t - 1]:+.2f})".replace(".", ",") for t in TH[1:] if s[t] > s[t - 1]]
tulis("2_line_NTN_NTT_vs_target.xlsx", pd.DataFrame({"Tahun": TH, "NTN NTT": s.round(2).values,
        "Target NTN nasional (batas bawah)": [TARGET[t][0] for t in TH], "Target NTN nasional (batas atas)": [TARGET[t][1] for t in TH],
        "Garis impas": [100] * len(TH)}), [
    f"Grafik 2 (LINE): NTN NTT {RT}{K26}: SELALU di bawah 100 dan SELALU jauh di bawah target NTN nasional.",
    "JUJUR soal tren: turun 2020-2022 dan terendah 2024 (89,49), tapi NAIK pada: " + ", ".join(naik) + " -> tulis 'cenderung menurun / fluktuatif di bawah 100', BUKAN 'turun terus'.",
    "Target 2020-2024: Renstra KKP 2020-2024 (Permen KP 17/2020), tercantum di Laporan Kinerja KKP 2024 Lampiran 4: 2020=102, 2021=103, 2022=105, 2023=106, 2024=107 (semula); target 2024 direvisi jadi 108 (Permen KP 15/2024; LKj KKP 2024 Tabel 4).",
    "Target 2025-2029: Renstra KKP 2025-2029 (Permen KP 18/2025) hlm. 120: 2025 = 105-108, 2026 = 106-108, 2027 = 107-108, 2028 = 108-109, 2029 = 109-110.",
    "Target ini target NASIONAL (bukan khusus NTT). Renstra KKP mengacu RPJMN; angka RPJMN 2025-2029 ada di Lampiran II Perpres 12/2025.",
    "Link: https://www.kkp.go.id/download-pdf-akuntabilitas-kinerja/akuntabilitas-kinerja-pelaporan-kinerja-laporan-kinerja-final-tahun-2024.pdf",
    "Link: https://ppid.kkp.go.id/media/uploads/document_information_public/RENSTRA_KKP_2025_-_2029_PermenKP_no_18_tahun_2025_asjtpf6.pdf"])
c3 = [f"Grafik 3 (BAR per tahun): 5 provinsi NTN TERENDAH tiap tahun {RT}{K26}, urut turun; NTT merah."]
c3 += ([f"JUJUR: NTT terendah setiap tahun KECUALI {', '.join(map(str, TIDAK_TERENDAH))} (Papua Barat Daya lebih rendah)."] if TIDAK_TERENDAH
       else ["NTT SELALU terendah setiap tahun."])
c3 += [f"Pada 2020 NTT hanya TIPIS lebih rendah dari Bengkulu ({koma(w.loc[PROV, 2020])} vs {koma(w.loc['BENGKULU', 2020])}).",
       "Cara di Excel: blok tabel -> Insert -> Clustered Column; warnai batang NTT merah; atur sumbu tegak mulai 80."]
tulis("3_bar_per_tahun_5_provinsi_NTN_terendah.xlsx", pd.DataFrame(baris), c3)
print(f"OK {OUT}")
print(s.round(2).to_dict())

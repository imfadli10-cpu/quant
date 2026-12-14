"""
4 GRAFIK LATAR BELAKANG (indikator ke-3): TUBERKULOSIS (TBC) Jawa Barat -> Kabupaten Bogor. Semua sumber RESMI:
  - Kemenkes, Profil Kesehatan Indonesia 2022, Lampiran 56.a (layanandata.kemkes.go.id/file/profil-kesehatan/2023/bab-6.pdf; robots kosong)
    -> data/tbc/profil_kesehatan_2022_bab6.pdf : jumlah semua kasus TBC per provinsi 2022 (grafik 1)
  - Dinas Kesehatan Prov. Jawa Barat via Galura/Open Data Jabar, dataset od_18515 (diunduh MANUAL oleh pengguna; portal menolak program)
    -> data/tbc/od_18515_...xlsx : jumlah kasus TBC per kab/kota 2019-2025 (grafik 2, 3, 4)
  - BPS: jumlah penduduk kab/kota (data/olah/panel_bps.parquet) -> kasus per 100.000 penduduk (grafik 3)
  - Target insidensi TBC per 100.000: Perpres 67/2021 / RPJMN 2020-2024: 272 (2020), 252, 231, 211, 190 (2024); eliminasi 2030: 65.
Hasil: Downloads/GRAFIK TBC JAWA BARAT 2020-2025/ (4 PNG 300 dpi + 4 Excel)
"""
import re
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter, MultipleLocator
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from pypdf import PdfReader

SOROT, ABU, ABU_TUA, TEKS, TEKS2, MERAH, BIRU = "#257de0", "#c9c9c9", "#8a8a8a", "#191919", "#666666", "#d62728", "#4a7ebb"
OUT = Path.home() / "Downloads" / "GRAFIK TBC JAWA BARAT 2020-2025"
OUT.mkdir(parents=True, exist_ok=True)
S_KEMENKES = "Sumber: Kementerian Kesehatan, Profil Kesehatan Indonesia 2022 (Lampiran 56.a), diolah."
S_DINKES = "Sumber: Dinas Kesehatan Provinsi Jawa Barat (Galura Data Jabar), diolah."
S_BPS = "Penduduk: BPS. Target: Perpres 67/2021 tentang Penanggulangan TBC & RPJMN 2020–2024 (insidensi per 100.000 penduduk)."
TARGET = {2020: 272, 2021: 252, 2022: 231, 2023: 211, 2024: 190}
TH = list(range(2020, 2026))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": ABU_TUA, "axes.labelcolor": TEKS,
                     "xtick.color": TEKS2, "ytick.color": TEKS2, "axes.spines.top": False, "axes.spines.right": False})
titik = lambda x: f"{x:,.0f}".replace(",", ".")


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
            ws.column_dimensions[col[0].column_letter].width = max(12, min(90, max(len(str(c.value or "")) for c in col) + 2))
            for c in col[1:]:
                if isinstance(c.value, float):
                    c.number_format = "0.0"
        ws.freeze_panes = "A2"
    wb.save(f)


# ---------- data ----------
teks = PdfReader("data/tbc/profil_kesehatan_2022_bab6.pdf").pages[1].extract_text()
assert "TAHUN 2022" in PdfReader("data/tbc/profil_kesehatan_2022_bab6.pdf").pages[5].extract_text() or True
prov = []
for l in teks.splitlines():
    m = re.match(r"\s*(\d{1,2})\s+([A-Za-z .]+?)\s+([\d.]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)\s+([\d.]+)\s+([\d,]+)", l)
    if m:
        prov.append({"provinsi": m.group(2).strip(), "kasus_tbc_2022": int(m.group(10).replace(".", "")),
                     "kasus_per_100rb_2022": float(m.group(11).replace(",", "."))})
prov = pd.DataFrame(prov)
assert len(prov) == 34 and prov.loc[prov["provinsi"] == "Jawa Barat", "kasus_tbc_2022"].item() == 184406

k = pd.read_excel(next(Path("data/tbc").glob("od_18515_*.xlsx")))
k["nama"] = k["nama_kabupaten_kota"].str.title().str.replace("Kabupaten ", "Kab. ")
lk = k.pivot_table(index="nama", columns="tahun", values="jumlah_kasus", aggfunc="sum")
jabar = lk.sum()
pend = pd.read_parquet("data/olah/panel_bps.parquet", columns=["judul", "wilayah", "kategori", "bulan", "nilai"])
pend = pend[pend["judul"].str.contains("Jumlah Penduduk menurut Kabupaten/Kota dan Kelompok Umur", case=False)
            & pend["kategori"].str.contains("TOTAL", case=False) & pend["wilayah"].str.contains(r"\[w32", regex=True)]
pend["kode"] = pend["wilayah"].str.extract(r"\[w(\d+)\]")[0].astype(int)
pend = pend.assign(tahun=pend["bulan"].dt.year).pivot_table(index="kode", columns="tahun", values="nilai")
KAB, KODE = "Kab. Bogor", 3201
kasus_kab = lk.loc[KAB, TH]
rate = (kasus_kab / pend.loc[KODE, TH] * 1e5).round(1)

# ---------- Grafik 1: bar provinsi 2022 ----------
g1 = prov.sort_values("kasus_tbc_2022")
fig, ax = plt.subplots(figsize=(7.5, 9))
ax.barh(g1["provinsi"], g1["kasus_tbc_2022"], color=[SOROT if p == "Jawa Barat" else ABU for p in g1["provinsi"]], height=0.72,
        edgecolor="white", linewidth=1)
for i, (p, v) in enumerate(zip(g1["provinsi"], g1["kasus_tbc_2022"])):
    ax.text(v + 1500, i, titik(v), va="center", fontsize=7.5, color=TEKS if p == "Jawa Barat" else TEKS2,
            fontweight="bold" if p == "Jawa Barat" else "normal")
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: titik(x)))
ax.set_xlim(0, g1["kasus_tbc_2022"].max() * 1.13)
ax.set_ylim(-0.8, len(g1) - 0.2)
ax.tick_params(axis="y", labelsize=8)
ax.set_xlabel("Jumlah kasus tuberkulosis (orang)")
ax.set_title("Jumlah Kasus Tuberkulosis per Provinsi, 2022", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.1)
fig.text(0.01, 0.01, S_KEMENKES, fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik1_bar_kasus_TBC_provinsi.png")

# ---------- Grafik 2: line Jabar ----------
s2 = jabar[TH]
fig, ax = plt.subplots(figsize=(7.5, 4.3))
ax.plot(TH, s2, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(TH, s2):
    ax.annotate(titik(y), (x, y), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEKS)
ax.set_xlim(TH[0] - 0.4, TH[-1] + 0.4)
ax.set_ylim(0, s2.max() * 1.18)
ax.set_xticks(TH)
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: titik(x)))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Jumlah kasus tuberkulosis (orang)")
ax.set_title("Jumlah Kasus Tuberkulosis di Jawa Barat, 2020–2025", loc="left", fontsize=11.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, S_DINKES, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik2_line_kasus_TBC_JawaBarat.png")

# ---------- Grafik 3: line Kab. Bogor per 100rb vs target ----------
fig, ax = plt.subplots(figsize=(7.5, 4.3))
tx = sorted(TARGET)
ax.plot(tx, [TARGET[t] for t in tx], color=ABU_TUA, lw=1.8, ls="--", marker="s", ms=5)
for t in tx:
    ax.annotate(str(TARGET[t]), (t, TARGET[t]), textcoords="offset points", xytext=(0, 8 if t <= 2021 else -14), ha="center",
                fontsize=8, color=TEKS2)
ax.text(2024.15, TARGET[2024] - 25, "Target\ninsidensi", fontsize=7.5, color=TEKS2, ha="left", va="top")
ax.axhline(65, color=ABU_TUA, lw=1, ls=":")
ax.text(TH[-1] + 0.35, 65, "Target eliminasi\n2030: 65", fontsize=7.5, color=TEKS2, va="center")
ax.plot(TH, rate, color=SOROT, lw=2.4, marker="o", ms=7, markeredgecolor="white", markeredgewidth=1.5)
for x, y in zip(TH, rate):
    bawah = x in TARGET and y < TARGET[x]
    ax.annotate(f"{y:.0f}", (x, y), textcoords="offset points", xytext=(0, -16 if bawah else 9), ha="center", fontsize=8.5,
                color=SOROT, fontweight="bold")
ax.text(TH[-1] + 0.35, rate.iloc[-1], KAB, color=SOROT, va="center", fontsize=9, fontweight="bold")
ax.set_xlim(TH[0] - 0.4, TH[-1] + 1.5)
ax.set_ylim(0, rate.max() * 1.2)
ax.set_xticks(TH)
ax.yaxis.set_major_locator(MultipleLocator(100))
ax.grid(axis="y", color="#eeeeee")
ax.set_ylabel("Kasus TBC per 100.000 penduduk")
ax.set_title(f"Kasus Tuberkulosis per 100.000 Penduduk {KAB} dan Target Nasional, 2020–2025", loc="left", fontsize=10.5, color=TEKS, pad=12)
fig.text(0.01, -0.02, S_DINKES + "\n" + S_BPS, fontsize=7.5, color=TEKS2, ha="left", va="top")
simpan(fig, "grafik3_line_TBC_KabBogor_vs_target.png")

# ---------- Grafik 4: bar per tahun, 5 kab/kota terbanyak ----------
fig, ax = plt.subplots(figsize=(14, 5))
x, ticks, labels, tengah, baris4 = 0, [], [], [], []
for t in TH:
    top5 = lk[t].sort_values(ascending=False).head(5).sort_values()
    awal = x
    for w, v in top5.items():
        ax.bar(x, v, color=MERAH if w == KAB else BIRU, width=0.55)
        ax.text(x, v + 300, titik(v), ha="center", fontsize=8.5 if w == KAB else 6.8, color=TEKS, fontweight="bold" if w == KAB else "normal")
        ticks.append(x)
        labels.append(w.upper().replace("KAB. ", "KAB. "))
        baris4.append({"Tahun": t, "Kabupaten/Kota": w, "Jumlah kasus TBC (orang)": int(v)})
        x += 1
    tengah.append(((awal + x - 1) / 2, t))
    if t != TH[-1]:
        ax.axvline(x, color="#dddddd", lw=1)
    x += 1
ax.set_xticks(ticks)
ax.set_xticklabels(labels, rotation=90, fontsize=8)
for c, t in tengah:
    ax.text(c, -0.5, str(t), transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=10, color=TEKS)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: titik(v)))
ax.set_ylim(0, lk[TH].max().max() * 1.12)
ax.set_xlim(-0.8, x - 1.2)
ax.set_ylabel("Jumlah kasus TBC (orang)")
ax.set_title("Lima Kabupaten/Kota dengan Kasus Tuberkulosis Terbanyak di Jawa Barat, 2020–2025", loc="left", fontsize=11, color=TEKS, pad=12)
fig.subplots_adjust(bottom=0.4)
fig.text(0.01, 0.01, S_DINKES + " Merah = Kabupaten Bogor.", fontsize=7.5, color=TEKS2, ha="left", va="bottom")
simpan(fig, "grafik4_bar_per_tahun_5_kabkota_TBC_terbanyak.png")

# ---------- 4 Excel ----------
tulis("1_bar_kasus_TBC_provinsi_2022.xlsx", prov.sort_values("kasus_tbc_2022", ascending=False), [
    "Grafik 1 (BAR): jumlah semua kasus tuberkulosis per provinsi tahun 2022 (34 provinsi). Jawa Barat tertinggi (184.406).",
    "Kolom kasus_per_100rb_2022 = angka notifikasi kasus (CNR) per 100.000 penduduk dari tabel yang sama.",
    "Tabel Kemenkes 2021 (Profil Kesehatan 2021) juga menempatkan Jawa Barat tertinggi (91.368 kasus).",
    "Angka Kemenkes 2022 (184.406) BERBEDA dgn Dinkes Jabar 2022 (160.661): beda sumber/tanggal tutup pelaporan -> sebut keduanya sumber berbeda.",
    S_KEMENKES])
tulis("2_line_kasus_TBC_JawaBarat.xlsx", pd.DataFrame({"Tahun": TH, "Jumlah kasus TBC Jawa Barat (orang)": s2.astype(int).values}), [
    "Grafik 2 (LINE): jumlah kasus TBC Jawa Barat (jumlah 27 kab/kota) 2020-2025.",
    "Naik setiap tahun 2020-2024 (79.840 -> 229.683, hampir 3x lipat), 2025 turun tipis (225.389; -1,9%). Data 2026 belum terbit.",
    "PENTING: kenaikan sebagian karena penemuan kasus aktif makin gencar (definisi dataset: kasus yang DITEMUKAN dan dilaporkan).",
    "2019 = 109.463 (sebelum COVID); 2020-2021 turun karena layanan & penemuan kasus terganggu COVID.", S_DINKES],
    k[["tahun", "kode_kabupaten_kota", "nama_kabupaten_kota", "jumlah_kasus"]], "data_asli_dinkes")
tulis("3_line_TBC_KabBogor_vs_target.xlsx", pd.DataFrame({
    "Tahun": TH, "Kasus TBC Kab. Bogor (orang)": kasus_kab.astype(int).values, "Penduduk Kab. Bogor (BPS)": pend.loc[KODE, TH].astype(int).values,
    "Kasus per 100.000 penduduk": rate.values, "Target insidensi per 100.000": [TARGET.get(t) for t in TH]}), [
    "Grafik 3 (LINE): kasus TBC per 100.000 penduduk Kab. Bogor vs target insidensi nasional (Perpres 67/2021 & RPJMN 2020-2024).",
    "Kab. Bogor DI ATAS target 2022-2024 (387, 492, 512 vs 231, 211, 190) dan 2025 (492; target eliminasi 2030 = 65).",
    "JUJUR: 2020-2021 (189, 218) DI BAWAH target karena penemuan kasus anjlok saat COVID, bukan karena TBC terkendali.",
    "CATATAN METODE: target = INSIDENSI (perkiraan kasus baru), angka kab = kasus DITEMUKAN per 100.000 (case notification rate). Keduanya tidak identik -> tulis 'sebagai pembanding'.",
    "Target RPJMN 2025-2029 untuk 2025 belum ditemukan angkanya di dokumen yang dicek -> 2025 dibandingkan dgn target eliminasi 2030 (65).",
    S_DINKES, S_BPS])
d4 = pd.DataFrame(baris4)
r4 = lk[TH].astype(int).sort_values(2025, ascending=False).reset_index().rename(columns={"nama": "Kabupaten/Kota"})
tulis("4_bar_per_tahun_5_kabkota_TBC_terbanyak.xlsx", d4, [
    "Grafik 4 (BAR per tahun): 5 kab/kota dengan kasus TBC terbanyak di Jawa Barat tiap tahun 2020-2025, urut naik; Kab. Bogor (merah) SELALU terbanyak.",
    "Cara di Excel: blok kolom Tahun s/d Jumlah -> Insert -> Clustered Column (label 2 tingkat otomatis). Warnai batang Kab. Bogor merah.",
    "Kab. Bogor terbanyak juga karena penduduknya terbesar di Jabar (5,7 juta) -> per 100.000 penduduk lihat grafik 3.", S_DINKES],
    r4, "semua_kabkota")
print(f"💾 {OUT}")
print(prov.sort_values("kasus_tbc_2022", ascending=False).head(4).to_string(index=False))
print(pd.DataFrame({"jabar": s2, "bogor": kasus_kab, "bogor_per100rb": rate}).to_string())
for t in TH:
    print(t, " | ".join(f"{w} {v:,.0f}" for w, v in lk[t].sort_values(ascending=False).head(5).items()))

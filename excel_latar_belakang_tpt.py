"""4 file Excel siap grafik untuk paket TPT (pasangan grafik_latar_belakang_tpt.py). Cara pakai: python excel_latar_belakang_tpt.py"""
import pandas as pd
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
OUT = Path.home()/"Downloads"/"Grafik_Latar_Belakang_TPT"
p = pd.read_parquet("data/bps_tpt_prov.parquet"); p = p[p.periode=="Agustus"]
lp = p.pivot_table(index="wilayah", columns="tahun", values="nilai")
k = pd.read_parquet("data/bps_tpt_kab.parquet")
k = k[(k.turvar=="Jumlah") & k.kode.str.startswith("32") & ~k.wilayah.str.contains("JAWA BARAT")]
lk = k.pivot_table(index="wilayah", columns="tahun", values="nilai")
nm = lambda w: w.title().replace("Dki","DKI").replace("Di ","DI ")
kab = lambda w: ("Kota " + w[5:]) if w.startswith("Kota ") else f"Kab. {w}"
SUMBER = "Sumber: BPS, Sakernas Agustus (API resmi webapi.bps.go.id; TPT provinsi var 543, TPT kab/kota var 2824), diolah."
th1 = list(range(2020, 2027))

def tulis(nama, utama, catatan, rincian=None, judul_rincian="rincian_per_tahun"):
    f = OUT/nama
    with pd.ExcelWriter(f, engine="openpyxl") as w:
        utama.to_excel(w, sheet_name="data_grafik", index=False)
        if rincian is not None: rincian.to_excel(w, sheet_name=judul_rincian, index=False)
        pd.DataFrame({"keterangan": catatan + [SUMBER]}).to_excel(w, sheet_name="keterangan", index=False)
    wb = load_workbook(f)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="257DE0")
            c.alignment = Alignment(wrap_text=True, vertical="center")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(12, min(60, max(len(str(c.value or "")) for c in col) + 2))
            for c in col[1:]:
                if isinstance(c.value, float): c.number_format = "0.00"
        ws.freeze_panes = "A2"
    wb.save(f); print("✅", f.name)

# 1. bar provinsi
g = lp[th1].copy(); nas = g.loc["INDONESIA"].mean(); g = g.drop(index="INDONESIA")
d1 = pd.DataFrame({"Provinsi": [nm(w) + ("*" if n < 7 else "") for w, n in zip(g.index, g.notna().sum(axis=1))],
                   "Rata-rata TPT 2020-2026 (%)": g.mean(axis=1).round(2).values, "Indonesia (%)": round(nas, 2)})
d1 = d1.sort_values("Rata-rata TPT 2020-2026 (%)", ascending=False)
r1 = g.round(2).reset_index().rename(columns={"wilayah": "Provinsi"}); r1["Provinsi"] = r1["Provinsi"].map(nm)
tulis("1_bar_TPT_provinsi.xlsx", d1, ["Grafik 1 (BAR): rata-rata TPT Agustus 2020-2026 per provinsi, diurutkan tertinggi -> terendah. Jawa Barat tertinggi.",
      "Kolom 'Indonesia (%)' = rata-rata nasional, bisa dipakai sbg garis pembanding (ubah jadi chart type Line pada combo chart).",
      "*Provinsi pemekaran 2022: rata-rata 2024-2026 saja (data sebelumnya belum ada)."], r1)
# 2. line Jabar
d2 = pd.DataFrame({"Tahun": th1, "Jawa Barat (%)": lp.loc["JAWA BARAT", th1].round(2).values, "Indonesia (%)": lp.loc["INDONESIA", th1].round(2).values})
tulis("2_line_TPT_JawaBarat_per_tahun.xlsx", d2, ["Grafik 2 (LINE): TPT Agustus Jawa Barat vs Indonesia 2020-2026.",
      "Catatan: turun 2020-2024, naik tipis 2025 (+0,02 poin), turun lagi 2026 -> tulis 'cenderung menurun, stagnan sejak 2024'.",
      "Tips Excel: blok kolom Tahun s/d Indonesia -> Insert -> Line with Markers. Kalau Tahun ikut jadi garis, klik kanan -> Select Data -> jadikan Tahun sbg Horizontal Axis Labels."])
# 3. line Bekasi vs target
th3 = list(range(2018, 2026))
d3 = pd.DataFrame({"Tahun": th3, "Kab. Bekasi (%)": lk.loc["Bekasi", th3].round(2).values, "Jawa Barat (%)": lp.loc["JAWA BARAT", th3].round(2).values,
                   "Target RPJMN batas bawah (%)": [None, None, 3.6, 3.6, 3.6, 3.6, 3.6, 4.0],
                   "Target RPJMN batas atas (%)": [None, None, 4.3, 4.3, 4.3, 4.3, 4.3, 5.0]})
r3 = lk.round(2).reset_index().rename(columns={"wilayah": "Kab/Kota"}); r3["Kab/Kota"] = r3["Kab/Kota"].map(kab)
tulis("3_line_TPT_KabBekasi_vs_target_RPJMN.xlsx", d3, ["Grafik 3 (LINE): TPT Kabupaten Bekasi 2018-2025 vs target RPJMN (tidak pernah tercapai).",
      "Target RPJMN 2020-2024 = 3,6-4,3% (Perpres 18/2020); RPJMN 2025-2029 = 4,0-5,0% pd 2029 (Perpres 12/2025). CEK ULANG di dokumen resmi sebelum dikutip.",
      "Target = target NASIONAL dipakai sbg acuan. 2018-2019 kosong (sebelum RPJMN 2020-2024).",
      "Data kab/kota baru tersedia s/d 2025 di API BPS. Lembar rincian_per_tahun = semua 27 kab/kota Jabar (kalau mau ganti kabupaten)."], r3, "semua_kabkota_Jabar")
# 4. bar 6 kab/kota
top = lk[2025].sort_values(ascending=False).head(6)
d4 = pd.DataFrame({"Kabupaten/Kota": [kab(w) for w in top.index], "TPT Agustus 2025 (%)": top.round(2).values, "Jawa Barat 2025 (%)": round(lp.loc["JAWA BARAT", 2025], 2)})
r4 = lk[[2025]].sort_values(2025, ascending=False).round(2).reset_index().rename(columns={"wilayah": "Kabupaten/Kota", 2025: "TPT Agustus 2025 (%)"})
r4["Kabupaten/Kota"] = r4["Kabupaten/Kota"].map(kab)
tulis("4_bar_TPT_6_kabkota_tertinggi_Jabar.xlsx", d4, ["Grafik 4 (BAR): 6 kab/kota dengan TPT tertinggi di Jawa Barat, Agustus 2025. Kab. Bekasi tertinggi (8,78%), tipis di atas Kota Cimahi (8,75%).",
      "Kolom 'Jawa Barat 2025 (%)' = garis pembanding provinsi (combo chart: ubah seri ini jadi Line)."], r4, "semua_kabkota_2025")

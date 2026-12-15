"""
Grafik Excel ASLI (bisa diedit) untuk paket NTN NTT 2020-2025: 1 file, 3 lembar (NTP NTT, 5 provinsi terendah, NTN vs target + selaput).
Data dibaca dari 3 Excel hasil grafik_latar_belakang_ntp_ntt.py (jalankan itu dulu). Hasil: Downloads/GRAFIK NTN NTT (EXCEL BISA DIEDIT)/
"""
from pathlib import Path

import pandas as pd
import xlsxwriter

DL = Path.home() / "Downloads"
ASAL = DL / "GRAFIK NTN NELAYAN NTT 2020-2025 (DENGAN PANDUAN EXCEL)"
OUT = DL / "GRAFIK NTN NTT (EXCEL BISA DIEDIT)"
OUT.mkdir(exist_ok=True)
d1 = pd.read_excel(ASAL / "1_line_NTP_NTT.xlsx", sheet_name="data_grafik")
d2 = pd.read_excel(ASAL / "2_bar_per_tahun_5_provinsi_NTN_terendah.xlsx", sheet_name="siap_excel", dtype={"Tahun": str})
d3 = pd.read_excel(ASAL / "3_line_NTN_NTT_vs_target.xlsx", sheet_name="data_grafik")
assert len(d1) == len(d3) == 6 and len(d2) == 30

BIRU, BIRU2, MERAH, ABU, ABU2 = "#257DE0", "#4A7EBB", "#D62728", "#8A8A8A", "#BFBFBF"
wb = xlsxwriter.Workbook(OUT / "grafik_NTN_NTT_2020-2025.xlsx")
kepala = wb.add_format({"bold": True, "font_color": "white", "bg_color": BIRU, "text_wrap": True, "valign": "vcenter"})
dua = wb.add_format({"num_format": "0.00"})


def lembar(nama, kolom):
    ws = wb.add_worksheet(nama)
    for j, (judul, isi) in enumerate(kolom):
        ws.write(0, j, judul, kepala)
        for i, v in enumerate(isi, 1):
            if v is None or (isinstance(v, float) and pd.isna(v)):
                continue
            if isinstance(v, str) and v.startswith("="):
                ws.write_formula(i, j, v, dua, HASIL[v])
            elif isinstance(v, str):
                ws.write_string(i, j, v)
            else:
                ws.write_number(i, j, v, dua if isinstance(v, float) else None)
    ws.set_column(0, len(kolom) - 1, 16)
    ws.freeze_panes(1, 0)
    return ws


HASIL = {}
garis = lambda w, c, **k: {"color": c, "width": w, **k}
titik = lambda c: {"type": "circle", "size": 8, "fill": {"color": c}, "border": {"color": "white"}}
label = lambda c, pos: {"value": True, "position": pos, "num_format": "0.00", "font": {"color": c, "bold": True, "size": 9}}
sumbu = lambda a, b, s, j: {"min": a, "max": b, "major_unit": s, "name": j, "num_format": "0", "name_font": {"bold": False, "size": 10},
                            "major_gridlines": {"visible": True, "line": {"color": "#EEEEEE"}}}
judul = lambda t: {"name": t, "name_font": {"size": 12, "bold": False}, "overlay": False}

# ---------- 1. NTP NTT ----------
n = "1_NTP_NTT"
ws = lembar(n, [("Tahun", d1["Tahun"].astype(str)), ("NTP NTT", d1.iloc[:, 1].astype(float)), ("Garis 100", [100] * 6)])
c = wb.add_chart({"type": "line"})
c.add_series({"name": [n, 0, 1], "categories": [n, 1, 0, 6, 0], "values": [n, 1, 1, 6, 1], "line": garis(2.5, BIRU), "marker": titik(BIRU),
              "data_labels": label(BIRU, "above")})
c.add_series({"name": [n, 0, 2], "categories": [n, 1, 0, 6, 0], "values": [n, 1, 2, 6, 2], "line": garis(1.25, ABU, dash_type="dash")})
c.set_title(judul("Nilai Tukar Petani (NTP) Nusa Tenggara Timur, 2020–2025"))
c.set_y_axis(sumbu(92, 104, 2, "NTP (2018=100)"))
c.set_legend({"position": "bottom"})
c.set_size({"width": 760, "height": 420})
ws.insert_chart("F2", c)

# ---------- 2. Lima provinsi terendah (sumbu 2 tingkat) ----------
n = "2_5_PROVINSI_TERENDAH"
ws = lembar(n, [("Tahun", d2["Tahun"].where(d2["Tahun"].notna(), None)), ("Provinsi", d2["Provinsi"]), ("NTN", d2["NTN"].astype(float)), ("Garis 100", [100] * 30)])
ws.set_column(1, 1, 24)
c = wb.add_chart({"type": "column"})
c.add_series({"name": [n, 0, 2], "categories": [n, 1, 0, 30, 1], "values": [n, 1, 2, 30, 2], "fill": {"color": BIRU2}, "gap": 50,
              "points": [{"fill": {"color": MERAH}} if p == "NTT" else None for p in d2["Provinsi"]],
              "data_labels": {"value": True, "position": "outside_end", "num_format": "0.00", "font": {"size": 8}, "fill": {"color": "white"}}})
g = wb.add_chart({"type": "line"})
g.add_series({"name": [n, 0, 3], "categories": [n, 1, 0, 30, 1], "values": [n, 1, 3, 30, 3], "line": garis(1.25, ABU, dash_type="dash")})
c.combine(g)
c.set_title(judul("Lima Provinsi dengan Nilai Tukar Nelayan (NTN) Terendah, 2020–2025"))
c.set_y_axis(sumbu(80, 105, 5, "NTN (2018=100)"))
c.set_x_axis({"num_font": {"size": 8, "rotation": -90}})
c.set_legend({"none": True})
c.set_size({"width": 1250, "height": 480})
ws.insert_chart("F2", c)

# ---------- 3. NTN NTT vs target + SELAPUT ----------
n = "3_NTN_vs_TARGET"
bw, at = d3.iloc[:, 2].astype(float), d3.iloc[:, 3].astype(float)
for i in range(6):
    HASIL[f"=C{i + 2}"], HASIL[f"=D{i + 2}-C{i + 2}"] = bw[i], at[i] - bw[i]
ws = lembar(n, [("Tahun", d3["Tahun"].astype(str)), ("NTN NTT", d3.iloc[:, 1].astype(float)), ("Target batas bawah", bw), ("Target batas atas", at),
                ("Garis 100", [100] * 6), ("Dasar (transparan)", [f"=C{i + 2}" for i in range(6)]), ("Selaput target (atas - bawah)", [f"=D{i + 2}-C{i + 2}" for i in range(6)])])
kat = [n, 1, 0, 6, 0]
c = wb.add_chart({"type": "area", "subtype": "stacked"})
c.add_series({"name": [n, 0, 5], "categories": kat, "values": [n, 1, 5, 6, 5], "fill": {"none": True}, "border": {"none": True}})
c.add_series({"name": [n, 0, 6], "categories": kat, "values": [n, 1, 6, 6, 6], "fill": {"color": ABU2, "transparency": 40}, "border": {"none": True}})
g = wb.add_chart({"type": "line"})
g.add_series({"name": [n, 0, 3], "categories": kat, "values": [n, 1, 3, 6, 3], "line": garis(2, ABU), "data_labels": {**label("#666666", "above"), "num_format": "0"}})
g.add_series({"name": [n, 0, 2], "categories": kat, "values": [n, 1, 2, 6, 2], "line": garis(2, ABU),
              "data_labels": {**label("#666666", "below"), "num_format": "0", "custom": [{"delete": True}] * 5 + [None]}})
g.add_series({"name": [n, 0, 4], "categories": kat, "values": [n, 1, 4, 6, 4], "line": garis(1.25, ABU, dash_type="dash")})
g.add_series({"name": [n, 0, 1], "categories": kat, "values": [n, 1, 1, 6, 1], "line": garis(2.5, BIRU), "marker": titik(BIRU), "data_labels": label(BIRU, "below")})
c.combine(g)
c.set_title(judul("Nilai Tukar Nelayan (NTN) Nusa Tenggara Timur dan Target Nasional, 2020–2025"))
c.set_y_axis(sumbu(85, 115, 5, "NTN (2018=100)"))
c.set_x_axis({"position_axis": "between"})
c.set_legend({"position": "bottom", "delete_series": [0]})
c.set_size({"width": 800, "height": 440})
ws.insert_chart("I2", c)
wb.close()
print("OK", OUT)

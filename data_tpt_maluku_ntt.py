"""TPT (Agustus, BPS) 2020-2025: 38 provinsi + kab/kota Maluku & NTT -> Downloads/DATA TPT 2020-2025 MALUKU & NTT (BPS)/"""
import base64, json, re, sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, "alat_kesra")
from pub import api

TH = range(2020, 2026)
def tahun(dom, var):
    d = api("list", model="th", domain=dom, var=var)["data"][1]
    return {str(x["th_id"]): int(x["th"]) for x in d if str(x["th"]).isdigit() and int(x["th"]) in TH}
def ambil(var, pilih_turvar, pilih_turtahun):
    o = {}
    for tid, th in tahun("0000", var).items():
        j = api("list", model="data", domain="0000", var=var, th=tid); C = j["datacontent"]
        tv = [x for x in j["turvar"] if pilih_turvar(x["label"].strip())]; tt = [x for x in j["turtahun"] if pilih_turtahun(x["label"].strip())]
        assert len(tv) == 1 and len(tt) == 1, (var, th, j["turvar"], j["turtahun"])
        for x in j["vervar"]:
            c = C.get(f"{x['val']}{var}{tv[0]['val']}{tid}{tt[0]['val']}")
            if c is not None: o[(str(x["val"]), re.sub("<[^>]+>", "", x["label"]).strip(), th)] = c
    return pd.Series(o)
p = ambil(543, lambda s: True, lambda s: s == "Agustus").unstack()
k = ambil(2824, lambda s: s == "Jumlah", lambda s: True).unstack()
p = p[[not n.upper().startswith("INDONESIA") for n in p.index.get_level_values(1)]]
ind = ambil(543, lambda s: True, lambda s: s == "Agustus").unstack()
ind = ind[[n.upper().startswith("INDONESIA") for n in ind.index.get_level_values(1)]]
print("Indonesia:", ind.round(2).values.tolist())
kab = {g: k[[c[:2] == g and len(c) == 4 and not c.endswith("00") for c in k.index.get_level_values(0)]] for g in ("81", "53")}
for g, t in kab.items(): print(g, t.shape, int(t.isna().sum().sum()), "kosong"); print(t.round(2).to_string())
P = p.reset_index(level=0, drop=True); P.index.name = "Provinsi"
rk = P.rank(ascending=False, method="min").astype("Int64")
print("peringkat Maluku:", rk.loc["MALUKU"].tolist(), "| NTT:", rk.loc["NUSA TENGGARA TIMUR"].tolist())
if "--simpan" in sys.argv:
    O = Path.home() / "Downloads" / "DATA TPT 2020-2025 MALUKU & NTT (BPS)"; O.mkdir(exist_ok=True)
    b64 = lambda v: base64.b64encode(f"{v}#2".encode()).decode().replace("=", "%3D")
    src = pd.DataFrame({"Keterangan": [
        "TPT = Tingkat Pengangguran Terbuka (%): persentase pengangguran terhadap angkatan kerja. Indikator BURUK: makin tinggi makin bermasalah.",
        "Semua angka TPT Agustus (Sakernas Agustus = estimasi resmi tahunan; hanya Agustus yang sampai tingkat kab/kota).",
        f"Provinsi: https://www.bps.go.id/id/statistics-table/2/{b64(543)}/tingkat-pengangguran-terbuka-menurut-provinsi.html (pilih Agustus)",
        f"Kab/kota: https://www.bps.go.id/id/statistics-table/2/{b64(2824)}/tingkat-pengangguran-terbuka-menurut-jenis-kelamin-dan-kabupaten-kota.html (kolom Jumlah)",
        "Papua Barat Daya, Papua Selatan, Papua Tengah, Papua Pegunungan baru ada angka TPT sejak 2024 (provinsi pemekaran).",
        "Indonesia (Agustus 2020-2025): " + ", ".join(f"{y}: {v:.2f}".replace(".", ",") for y, v in zip(TH, ind.values[0]))]})
    with pd.ExcelWriter(O / "TPT_2020-2025.xlsx", engine="openpyxl") as w:
        P.round(2).reset_index().to_excel(w, sheet_name="provinsi_38", index=False)
        rk.reset_index().to_excel(w, sheet_name="peringkat_provinsi", index=False)
        for g, nm in (("81", "kabkota_Maluku"), ("53", "kabkota_NTT")):
            t = kab[g].round(2).reset_index(); t.columns = ["Kode", "Kabupaten/Kota"] + list(TH); t.to_excel(w, sheet_name=nm, index=False)
        src.to_excel(w, sheet_name="keterangan", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "B2"
            for c in ws[1]: c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
            for c in ws.columns:
                ws.column_dimensions[c[0].column_letter].width = min(110, max(len(str(x.value or "")) for x in c) + 2)
                for x in c[1:]: x.alignment = Alignment(wrap_text=ws.title == "keterangan", vertical="top")
            for r in ws.iter_rows(min_row=2):
                if str(r[0].value).upper() in ("MALUKU", "NUSA TENGGARA TIMUR"):
                    for x in r: x.fill = PatternFill("solid", fgColor="FFF2CC")
    print("OK", O)

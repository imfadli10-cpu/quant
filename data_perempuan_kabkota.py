"""9 variabel pembangunan & pemberdayaan perempuan, 514 kab/kota, 2024, TANPA sel kosong (BPS webapi). Hasil: Downloads/DATA PEREMPUAN 514 KABKOTA 2024 (BPS)/"""
import base64, json, re, sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, "alat_kesra")
from pub import api

V = [("464", None, "Perempuan_Parlemen", "Persentase anggota parlemen (DPRD) yang perempuan", "Persen"),
     ("466", None, "Perempuan_Profesional", "Persentase perempuan di antara tenaga profesional", "Persen"),
     ("467", None, "Sumbangan_Pendapatan", "Persentase sumbangan perempuan dalam pendapatan kerja", "Persen"),
     ("461", "Perempuan", "Pengeluaran_Perempuan", "Pengeluaran per kapita yang disesuaikan, perempuan", "Ribu rupiah/orang/tahun"),
     ("2199", "Perempuan", "SMA_Perempuan", "Persentase perempuan umur 25+ berpendidikan SMA ke atas", "Persen"),
     ("457", "Perempuan", "HLS_Perempuan", "Harapan lama sekolah perempuan", "Tahun"),
     ("455", "Perempuan", "AHH_Perempuan", "Angka harapan hidup perempuan", "Tahun"),
     ("2197", None, "Lahir_Non_Faskes", "Persentase perempuan pernah kawin 15-49 tahun yang melahirkan (2 tahun terakhir) tidak di fasilitas kesehatan", "Persen (tabel BPS berupa proporsi 0-1, dikali 100)"),
     ("2198", None, "Melahirkan_Dini", "Persentase perempuan pernah kawin 15-49 tahun yang pertama kali melahirkan sebelum umur 20 tahun", "Persen (tabel BPS berupa proporsi 0-1, dikali 100)")]
PROV = pd.read_excel(next((Path.home() / "Downloads").glob("DATA KESEHATAN*/data_kabkota_2024.xlsx")), dtype={"Kode": str}).set_index("Kode")[["Provinsi", "Kabupaten/Kota"]]
kol, ket = {}, []
for v, jk, nama, arti, sat in V:
    j = api("list", model="data", domain="0000", var=v, th=124)
    tv = [x for x in j["turvar"] if jk is None or x["label"] == jk]
    assert len(tv) == 1 and len(j["turtahun"]) == 1, (v, j["turvar"], j["turtahun"])
    w = {str(x["val"]): x["label"] for x in j["vervar"]}
    s = pd.Series({k: j["datacontent"].get(f"{k}{v}{tv[0]['val']}124{j['turtahun'][0]['val']}") for k in PROV.index})
    beda = [(PROV.loc[k, "Kabupaten/Kota"], w.get(k)) for k in PROV.index if re.sub("[^a-z]", "", w.get(k, "").lower().replace("kota", "")) != re.sub("[^a-z]", "", PROV.loc[k, "Kabupaten/Kota"].lower().replace("kota", ""))]
    judul = j["var"][0]["label"]
    print(nama, "isi", s.notna().sum(), "nol", (s == 0).sum(), j["var"][0]["unit"], "| nama beda:", beda[:8])
    kol[nama] = (s.astype(float) * 100).round(1) if v in ('2197', '2198') else s.astype(float)
    ket.append({"Variabel": nama, "Arti": arti, "Satuan": j["var"][0]["unit"] or sat, "Judul tabel BPS": judul + (f" (pilih: {jk})" if jk else ""),
                "Link": f"https://www.bps.go.id/id/statistics-table/2/{base64.b64encode(f'{v}#2'.encode()).decode().replace("=", "%3D")}/{re.sub('[^a-z0-9]+', '-', judul.lower()).strip('-')}.html",
                "Catatan BPS": re.sub(r"<[^>]+>|\s+", " ", j["var"][0].get("note") or "").strip()[:600]})
d = pd.DataFrame(kol)
print(d.describe().round(2).T.to_string()); print(d.corr().round(2).to_string())
for c in d: print(c, "min", PROV.loc[d[c].idxmin(), "Kabupaten/Kota"], "maks", PROV.loc[d[c].idxmax(), "Kabupaten/Kota"])
print("nol parlemen:", PROV.loc[d.index[d["Perempuan_Parlemen"] == 0], "Kabupaten/Kota"].tolist()); print("DKI:", d.loc[[k for k in d.index if k[:2] == "31"]].to_string())
if "--simpan" in sys.argv:
    assert d.shape == (514, 9) and not d.isna().any().any()
    OUT = Path.home() / "Downloads" / "DATA PEREMPUAN 514 KABKOTA 2024 (BPS)"; OUT.mkdir(exist_ok=True)
    t = PROV.join(d).reset_index()
    t.to_csv(OUT / "data_perempuan_2024.csv", index=False)
    with pd.ExcelWriter(OUT / "data_perempuan_2024.xlsx", engine="openpyxl") as w:
        t.to_excel(w, sheet_name="data", index=False); pd.DataFrame(ket).to_excel(w, sheet_name="variabel_dan_sumber", index=False)
        pd.DataFrame({"Catatan": ["514 kabupaten/kota, 2024, tidak ada sel kosong. Semua tabel dari BPS pusat.",
            "Angka 0 adalah angka asli BPS, bukan data kosong: Perempuan_Parlemen = 0 di 22 daerah (tidak ada anggota DPRD perempuan), Lahir_Non_Faskes = 0 di %d daerah." % (d["Lahir_Non_Faskes"] == 0).sum(),
            "Perempuan_Parlemen di 6 wilayah DKI Jakarta nilainya sama (25,47) karena kota/kabupaten di DKI tidak punya DPRD sendiri.",
            "Nama daerah mengikuti daftar BPS (mis. Toba Samosir = Toba, Mamuju Utara = Pasangkayu, Maluku Tenggara Barat = Kepulauan Tanimbar)."]}).to_excel(w, sheet_name="catatan", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "D2" if ws.title == "data" else "B2"
            for c in ws[1]: c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
            for c in ws.columns:
                ws.column_dimensions[c[0].column_letter].width = min(70, max(len(str(x.value or "")) for x in c) + 2)
                for x in c[1:]: x.alignment = Alignment(wrap_text=True, vertical="top")
    r = next((Path.home() / "Downloads").glob("TUGAS KELOMPOK PENGELUARAN*/vektor_matriks.R")).read_text(encoding="utf-8")
    r = r.replace("data_pengeluaran_makanan_2025.csv", "data_perempuan_2024.csv").replace("X <- as.matrix(data[, -1]) / 1000        # buang nama daerah; satuan jadi RIBU rupiah",
        "X <- as.matrix(data[, -(1:3)])          # buang Kode, Provinsi, Kabupaten/Kota\nX[, \"Pengeluaran_Perempuan\"] <- X[, \"Pengeluaran_Perempuan\"] / 1000   # jadi JUTA rupiah/orang/tahun")
    assert "JUTA" in r; (OUT / "vektor_matriks.R").write_text(r, encoding="utf-8")
    print("OK", OUT)
for k in ket: print(k["Link"]); print("   ", k["Catatan BPS"][:350])

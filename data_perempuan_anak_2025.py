"""9 variabel perempuan, ibu & bayi, gizi keluarga: 514 kab/kota, SEMUA 2025, TANPA sel kosong, tidak beririsan dgn variabel kelompok 2-6 (BPS webapi)."""
import base64, json, re, sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

sys.path.insert(0, "alat_kesra")
from pub import api

P100 = "Persen (di tabel BPS berupa proporsi 0-1, dikali 100)"
V = [("464", None, "Perempuan_Parlemen", "Persentase anggota parlemen (DPRD) yang perempuan", "Persen", "Perempuan"),
     ("2200", "Perempuan", "TPAK_Perempuan", "Tingkat partisipasi angkatan kerja perempuan (umur 15 tahun ke atas)", "Persen", "Perempuan"),
     ("457", "Perempuan", "HLS_Perempuan", "Harapan lama sekolah perempuan", "Tahun", "Perempuan"),
     ("2198", None, "Melahirkan_Dini", "Persentase perempuan pernah kawin 15-49 tahun yang pertama kali melahirkan sebelum umur 20 tahun", P100, "Ibu dan bayi"),
     ("2802", None, "Angka_Kelahiran", "Angka kelahiran total (TFR): rata-rata jumlah anak per perempuan", "Anak per perempuan", "Ibu dan bayi"),
     ("2811", None, "Kematian_Bayi", "Angka kematian bayi (meninggal sebelum umur 1 tahun)", "Per 1.000 kelahiran hidup", "Ibu dan bayi"),
     ("2555", "TELUR DAN SUSU", "Belanja_Telur_Susu", "Rata-rata pengeluaran per kapita seminggu untuk telur dan susu", "Rupiah/kapita/minggu", "Gizi keluarga"),
     ("2559", "BUAH-BUAHAN", "Belanja_Buah", "Rata-rata pengeluaran per kapita seminggu untuk buah-buahan", "Rupiah/kapita/minggu", "Gizi keluarga"),
     ("2124", "ROKOK DAN TEMBAKAU", "Belanja_Rokok", "Rata-rata pengeluaran per kapita seminggu untuk rokok dan tembakau", "Rupiah/kapita/minggu", "Gizi keluarga")]
DL = Path.home() / "Downloads"
PROV = pd.read_excel(next(DL.glob("DATA KESEHATAN*/data_kabkota_2024.xlsx")), dtype={"Kode": str}).set_index("Kode")[["Provinsi", "Kabupaten/Kota"]]
h = lambda t: re.sub("[^a-z]", "", re.sub(r"\b(kota|kodya|kab|kabupaten)\b", "", re.sub(r"<[^>]+>", "", str(t)).lower().replace("kep.", "kepulauan")))
kol, ket = {}, []
for v, kat, nama, arti, sat, blok in V:
    j = api("list", model="data", domain="0000", var=v, th=125)
    b = lambda t: re.sub(r"<[^>]+>|&nbsp;", "", t).strip()
    tv = [x for x in j["turvar"] if kat is None or b(x["label"]) == kat]
    tt = [x for x in j["turtahun"] if b(x["label"]).lower() in ("tahun", "tahunan")] or j["turtahun"]
    assert len(tv) == 1 and len(tt) == 1, (v, j["turvar"], j["turtahun"])
    w = {str(x["val"]): x["label"] for x in j["vervar"]}
    s = pd.Series({k: j["datacontent"].get(f"{k}{v}{tv[0]['val']}125{tt[0]['val']}") for k in PROV.index}, dtype=object)
    beda = [(k, PROV.loc[k, "Kabupaten/Kota"], w.get(k)) for k in PROV.index if h(w.get(k)) != h(PROV.loc[k, "Kabupaten/Kota"])]
    judul = j["var"][0]["label"].strip()
    print(nama, "| isi", s.notna().sum(), "| nol", (s == 0).sum(), "| nama beda:", len(beda), beda[:14])
    kol[nama] = (s.astype(float) * 100).round(1) if v == "2198" else s.astype(float)
    ket.append({"Variabel": nama, "Kelompok": blok, "Arti": arti, "Satuan": sat, "Judul tabel BPS": " ".join(judul.split()) + (f" (pilih: {kat})" if kat else ""),
                "Link": f"https://www.bps.go.id/id/statistics-table/2/{base64.b64encode(f'{v}#2'.encode()).decode().replace('=', '%3D')}/{re.sub('[^a-z0-9]+', '-', judul.lower()).strip('-')}.html"})
d = pd.DataFrame(kol)
print(d.describe().round(2).T.to_string()); print(d.corr().round(2).to_string())
for c in d: print(c, "min", PROV.loc[d[c].idxmin(), "Kabupaten/Kota"], "| maks", PROV.loc[d[c].idxmax(), "Kabupaten/Kota"])
if "--simpan" in sys.argv:
    assert d.shape == (514, 9) and not d.isna().any().any()
    OUT = DL / "DATA PEREMPUAN, IBU-BAYI, GIZI 514 KABKOTA 2025 (BPS)"; OUT.mkdir(exist_ok=True)
    t = PROV.join(d).reset_index(); t.to_csv(OUT / "data_perempuan_anak_2025.csv", index=False)
    cat = pd.DataFrame({"Catatan": ["514 kabupaten/kota (38 provinsi), semua variabel tahun 2025, tidak ada sel kosong. Semua tabel dari BPS pusat.",
        f"Perempuan_Parlemen = 0 di {(d['Perempuan_Parlemen'] == 0).sum()} daerah adalah angka asli BPS, bukan data kosong.",
        "Perempuan_Parlemen di 6 wilayah DKI Jakarta nilainya sama karena kota/kabupaten di DKI tidak punya DPRD sendiri.",
        "Angka_Kelahiran dan Kematian_Bayi = hasil Survei Penduduk Antar Sensus (SUPAS) 2025.",
        "Nama daerah mengikuti daftar BPS (mis. Toba Samosir = Toba, Mamuju Utara = Pasangkayu, Maluku Tenggara Barat = Kepulauan Tanimbar)."]})
    with pd.ExcelWriter(OUT / "data_perempuan_anak_2025.xlsx", engine="openpyxl") as w:
        t.to_excel(w, sheet_name="data", index=False); pd.DataFrame(ket).to_excel(w, sheet_name="variabel_dan_sumber", index=False); cat.to_excel(w, sheet_name="catatan", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "D2" if ws.title == "data" else "A2"
            for c in ws[1]: c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")
            for c in ws.columns:
                ws.column_dimensions[c[0].column_letter].width = min(80, max(len(str(x.value or "")) for x in c) + 2)
                for x in c[1:]: x.alignment = Alignment(wrap_text=True, vertical="top")
    r = next(DL.glob("TUGAS KELOMPOK PENGELUARAN*/vektor_matriks.R")).read_text(encoding="utf-8")
    r = r.replace("data_pengeluaran_makanan_2025.csv", "data_perempuan_anak_2025.csv").replace("X <- as.matrix(data[, -1]) / 1000        # buang nama daerah; satuan jadi RIBU rupiah",
        'X <- as.matrix(data[, -(1:3)])          # buang Kode, Provinsi, Kabupaten/Kota\nrp <- c("Belanja_Telur_Susu", "Belanja_Buah", "Belanja_Rokok")\nX[, rp] <- X[, rp] / 1000               # belanja jadi RIBU rupiah')
    i = r.index("data <- read.csv("); r = r[:i] + f'data <- read.csv("{(OUT / "data_perempuan_anak_2025.csv").as_posix()}")\n' + r[r.index("\n", i) + 1:]
    assert "rp <-" in r; (OUT / "vektor_matriks.R").write_text(r, encoding="utf-8"); print("OK", OUT)
for k in ket: print(k["Link"])

"""
Unduh PDRB SEKTOR PERTAMBANGAN & PENGGALIAN (kategori B) menurut KABUPATEN/KOTA dari API resmi BPS (domain 0000)
-> file Excel di folder Downloads laptop.
Sumber: var 2775 (ADHK 2010=100) & 2776 (ADH Berlaku), "PDRB Triwulanan ... Menurut 17 Kategori Lapangan Usaha di Kabupaten/Kota",
Milyar Rupiah. Di API nasional variabel ini baru tersedia tahun 2026 (triwulanan).
Lembar Excel: ADHK_pertambangan, ADHB_pertambangan (lebar: 1 baris per kab/kota, kolom per triwulan), porsi_pertambangan
(pertambangan / PDRB total, ADHB), data_panjang (semua angka mentah 17 kategori), keterangan.
Cara pakai: python unduh_pdrb_kabkota.py
"""
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

KUNCI = Path("kunci_bps.txt").read_text().strip()
API = "https://webapi.bps.go.id/v1/api/list"
VAR = {2775: "ADHK", 2776: "ADHB"}


def minta(params):
    for coba in range(4):
        try:
            r = requests.get(API, params={**params, "domain": "0000", "key": KUNCI}, timeout=90)
            if r.status_code == 429:
                time.sleep(20 * (coba + 1))
                continue
            return r.json()
        except (requests.RequestException, ValueError):
            time.sleep(10)
    raise SystemExit("❌ API BPS tidak menjawab")


baris = []
for vid, jenis in VAR.items():
    th = minta({"model": "th", "var": vid})
    kode_th = [x["th_id"] for x in th["data"][1]]
    j = minta({"model": "data", "var": vid, "th": ";".join(str(k) for k in kode_th)})
    if j.get("data-availability") != "available":
        raise SystemExit(f"❌ var {vid}: data tidak tersedia")
    isi = j["datacontent"]
    for vv in j["vervar"]:
        for tv in j["turvar"]:
            for t in j["tahun"]:
                for tt in j["turtahun"]:
                    k = f"{vv['val']}{vid}{tv['val']}{t['val']}{tt['val']}"
                    if k in isi:
                        baris.append({"jenis": jenis, "kode_wilayah": str(vv["val"]), "kabupaten_kota": vv["label"].strip(),
                                      "kategori": tv["label"].strip(), "tahun": int(t["label"]), "periode": tt["label"].strip(),
                                      "nilai_miliar_rp": pd.to_numeric(isi[k], errors="coerce")})
    print(f"✅ var {vid} ({jenis}): tahun {[t['label'] for t in j['tahun']]}, {len(j['vervar'])} wilayah")

d = pd.DataFrame(baris)
# provinsi dari 2 digit pertama kode wilayah (daftar domain provinsi resmi BPS)
pv = requests.get("https://webapi.bps.go.id/v1/api/domain", params={"type": "prov", "key": KUNCI}, timeout=60).json()
peta_prov = {str(x["domain_id"])[:2]: x["domain_name"] for x in pv["data"][1]}
# 4 provinsi hasil pemekaran 2022 BELUM ada di daftar domain API (Des 2026) -> nama resmi ditambahkan manual
for kode, nama in {"92": "Papua Barat Daya", "95": "Papua Selatan", "96": "Papua Tengah", "97": "Papua Pegunungan"}.items():
    peta_prov.setdefault(kode, nama)
d.insert(1, "provinsi", d["kode_wilayah"].str[:2].map(peta_prov))
if d["provinsi"].isna().any():
    raise SystemExit(f"❌ provinsi tak dikenal utk kode {sorted(d.loc[d.provinsi.isna(), 'kode_wilayah'].str[:2].unique())}")
d["kolom"] = d["tahun"].astype(str) + " " + d["periode"]

tambang = d[d["kategori"].str.startswith("B ")]
idx = ["kode_wilayah", "provinsi", "kabupaten_kota"]
lebar = {j: tambang[tambang["jenis"] == j].pivot_table(index=idx, columns="kolom", values="nilai_miliar_rp", aggfunc="first").reset_index()
         for j in VAR.values()}
total = d[(d["jenis"] == "ADHB") & d["kategori"].str.startswith("Produk Domestik")].pivot_table(
    index=idx, columns="kolom", values="nilai_miliar_rp", aggfunc="first")
b = lebar["ADHB"].set_index(idx)
porsi = (b / total.reindex(b.index)).round(4).reset_index()

ket = pd.DataFrame({"keterangan": [
    "Sumber: API resmi BPS (webapi.bps.go.id), domain nasional 0000",
    "var 2775 = PDRB Triwulanan Atas Dasar Harga Konstan (2010=100) Menurut 17 Kategori Lapangan Usaha di Kabupaten/Kota",
    "var 2776 = PDRB Triwulanan Atas Dasar Harga Berlaku Menurut 17 Kategori Lapangan Usaha di Kabupaten/Kota",
    "Satuan: Miliar Rupiah. Kategori B = Pertambangan dan Penggalian.",
    "porsi_pertambangan = PDRB pertambangan / PDRB total (harga berlaku); 0,5 = 50%.",
    "Catatan: di API nasional variabel ini BARU tersedia tahun 2026. Histori tahun sebelumnya ada di situs BPS provinsi/kabupaten masing-masing.",
    f"Diunduh: {datetime.now():%Y-%m-%d %H:%M} WIB"]})

out = Path.home() / "Downloads" / f"PDRB_Pertambangan_KabKota_{datetime.now():%Y-%m-%d}.xlsx"
with pd.ExcelWriter(out, engine="openpyxl") as w:
    lebar["ADHK"].to_excel(w, sheet_name="ADHK_pertambangan", index=False)
    lebar["ADHB"].to_excel(w, sheet_name="ADHB_pertambangan", index=False)
    porsi.to_excel(w, sheet_name="porsi_pertambangan", index=False)
    d.drop(columns="kolom").to_excel(w, sheet_name="data_panjang", index=False)
    ket.to_excel(w, sheet_name="keterangan", index=False)
print(f"💾 {out}")
print(f"   {len(lebar['ADHB'])} kab/kota, periode: {sorted(tambang['kolom'].unique())}")
top = lebar["ADHB"].set_index(idx).iloc[:, -1].sort_values(ascending=False).head(5)
print("   5 terbesar (ADHB, periode terakhir, miliar Rp):")
for (k, p, n), v in top.items():
    print(f"     {n} ({p}): {v:,.0f}")

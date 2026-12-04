"""
Susun Excel PDRB PERTAMBANGAN per kabupaten/kota dari data/bps_kabkota/semua.parquet (hasil unduh_pdrb_kabkota_histori.py).
Dipanggil otomatis oleh unduh_pdrb_kabkota_histori.py, atau sendiri: python buat_excel_pdrb_kabkota.py
ATURAN (data tiap BPS kabupaten berbeda gaya):
  - tahun dari kolom tahun; kalau kosong dari periode ('2024'); baris IPM/metode lain dibuang.
  - triwulan = periode 'Triwulan I..IV' / 'I..IV'; tahunan = selain itu. Tahunan dari tabel tahunan; kalau tidak ada, jumlah 4 triwulan (lengkap saja).
  - baris tambang UTAMA = label memuat 'pertambang' tapi BUKAN subsektor (minyak/gas/batu bara/bijih/logam/lainnya); kalau masih >1, ambil terbesar.
  - total PDRB = label 'Produk Domestik Regional Bruto'/'PDRB'/'Jumlah'/'Total' (bukan per kapita/tanpa migas); ambil terbesar.
  - CEK MUTU: tambang > total PDRB, atau total tidak ada -> angka DIKOSONGKAN di lembar utama & dicatat di lembar 'ditandai'
    (contoh nyata: tabel BPS Sabu Raijua 2024 tertukar, listrik Rp408 T padahal total Rp1,7 T).
"""
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

FOLDER = Path("data/bps_kabkota")
SUB = re.compile(r"minyak|gas|batu ?bara|bijih|logam|lainnya|lignit|panas bumi|uranium|migas", re.I)
TOTAL = re.compile(r"produk domestik regional bruto|^\W*pdrb\W*$|^\W*(jumlah|total)\b", re.I)
BUKAN_TOTAL = re.compile(r"kapita|tanpa|non ?migas|nonmigas|sektor", re.I)
KUARTAL = re.compile(r"triwulan|kuartal|quarter|^\s*(I|II|III|IV)\s*\**$", re.I)


def nomor_kuartal(p):
    m = re.search(r"\b(IV|III|II|I)\b|([1-4])", str(p))
    return {"I": 1, "II": 2, "III": 3, "IV": 4}.get(m.group(1)) if m and m.group(1) else (int(m.group(2)) if m else None)


def tahunan(d, label_ok):
    """nilai tahunan (miliar Rp) per kab x jenis x tahun utk baris yg lolos label_ok; terbesar bila >1 label."""
    x = d[label_ok].copy()
    q = x["periode"].fillna("").str.contains(KUARTAL)
    th = x[~q].groupby(["domain", "jenis", "tahun2"])["nilai_miliar_rp"].max()
    xq = x[q].copy()
    xq["kw"] = xq["periode"].map(nomor_kuartal)
    xq = xq.dropna(subset=["kw"]).groupby(["domain", "jenis", "tahun2", "kw", "lapangan_usaha"])["nilai_miliar_rp"].first()
    xq = xq.groupby(["domain", "jenis", "tahun2", "lapangan_usaha"]).agg(["sum", "count"])
    xq = xq[xq["count"] == 4]["sum"].groupby(["domain", "jenis", "tahun2"]).max()
    xq = xq[~xq.index.isin(th.index)]
    return pd.concat([th.rename("nilai").to_frame().assign(sumber="tabel tahunan"),
                      xq.rename("nilai").to_frame().assign(sumber="jumlah 4 triwulan")])


def buat(d, gagal):
    d = d[~d["periode"].fillna("").str.contains("metode|IPM|UHH", case=False)].copy()
    t2 = d["tahun_angka"].astype("Float64")
    t2 = t2.fillna(pd.to_numeric(d["periode"].str.extract(r"((?:19|20)\d{2})")[0], errors="coerce"))
    d["tahun2"] = t2.astype("Int64")
    d = d[d["tahun2"].notna()]
    lab = d["lapangan_usaha"].fillna("")
    tb = tahunan(d, lab.str.contains("pertambang", case=False) & ~lab.str.contains(SUB))
    tot = tahunan(d, lab.str.contains(TOTAL) & ~lab.str.contains(BUKAN_TOTAL))
    # --- KOREKSI SATUAN: bandingkan dgn angka NASIONAL BPS 2026 (var 2775/2776, miliar Rp, satuan pasti) ---
    # (contoh nyata: tabel Kepahiang & Kota Batu bertuliskan 'Miliar Rupiah' padahal isinya JUTA)
    koreksi = []
    acuan_f = FOLDER / "acuan_nasional_2026.parquet"
    if acuan_f.exists():
        ac = pd.read_parquet(acuan_f)
        ac = ac[ac["periode"].isin(["Triwulan I", "Triwulan II"])]
        ac_tot = ac[ac["kategori"].str.startswith("Produk Domestik")].groupby(["kode_wilayah", "jenis"])["nilai_miliar_rp"].sum() * 2
        ac_tb = ac[ac["kategori"].str.startswith("B ")].groupby(["kode_wilayah", "jenis"])["nilai_miliar_rp"].sum() * 2
        nama_ac = ac.drop_duplicates("kode_wilayah").set_index("kode_wilayah")["kabupaten_kota"]
        kunci = lambda s: re.sub(r"[^a-z]", "", str(s).lower().replace("kota ", "kota"))
        dari_nama = {kunci(n): k for k, n in nama_ac.items()}
        info0 = d.drop_duplicates("domain").set_index("domain")["kabupaten_kota"]
        # PER TAHUN: satuan bisa berganti antar tahun di tabel yang SAMA (Kepahiang 2023-24 juta, 2025 miliar)
        for key in tb.index:
            dom, jen, th = key
            kd = dom if dom in nama_ac.index else dari_nama.get(kunci(info0.get(dom)))
            if kd is None:
                continue
            if key in tot.index and pd.notna(tot.loc[key, "nilai"]) and ac_tot.get((kd, jen)):
                r, dasar = tot.loc[key, "nilai"] / ac_tot[(kd, jen)], "total PDRB"
            elif ac_tb.get((kd, jen)) and pd.notna(tb.loc[key, "nilai"]):
                r, dasar = tb.loc[key, "nilai"] / ac_tb[(kd, jen)], "PDRB tambang"
            else:
                continue
            f = 1e-3 if 80 < r < 15000 else (1e3 if 1 / 15000 < r < 1 / 80 else (1e-6 if 8e4 < r < 1.5e7 else 1.0))
            if f != 1.0:
                koreksi.append({"domain": dom, "jenis": jen, "tahun2": th, "dasar": dasar, "rasio_thd_nasional_2026": r, "faktor": f})
                tb.loc[key, "nilai"] *= f
                if key in tot.index:
                    tot.loc[key, "nilai"] *= f
    koreksi = pd.DataFrame(koreksi, columns=["domain", "jenis", "tahun2", "dasar", "rasio_thd_nasional_2026", "faktor"])
    print(f"   koreksi satuan (vs nasional 2026): {len(koreksi)} kab x jenis")
    g = tb.join(tot["nilai"].rename("total_pdrb"), how="left")
    g["porsi"] = g["nilai"] / g["total_pdrb"]
    g["masalah"] = None
    g.loc[g["total_pdrb"].isna(), "masalah"] = "total PDRB tidak ada (tidak bisa dicek)"
    g.loc[g["porsi"] > 1.0001, "masalah"] = "tambang > total PDRB (tabel sumber rusak/tertukar)"
    g.loc[g["nilai"] < 0, "masalah"] = "nilai negatif"
    info = d.drop_duplicates("domain").set_index("domain")[["provinsi", "kabupaten_kota"]]
    g = g.reset_index().join(info, on="domain")
    rusak = g["masalah"].fillna("").str.startswith(("tambang >", "nilai negatif"))
    idx = ["domain", "provinsi", "kabupaten_kota"]
    lembar = {}
    for j in ("ADHB", "ADHK"):
        x = g[(g["jenis"] == j) & ~rusak]
        lembar[f"{j}_pertambangan"] = x.pivot_table(index=idx, columns="tahun2", values="nilai", aggfunc="first").round(3).reset_index()
    x = g[(g["jenis"] == "ADHB") & ~rusak & g["porsi"].notna()]
    lembar["porsi_tambang_ADHB"] = x.pivot_table(index=idx, columns="tahun2", values="porsi", aggfunc="first").round(4).reset_index()
    ditandai = g[g["masalah"].notna()][idx + ["jenis", "tahun2", "nilai", "total_pdrb", "masalah"]].sort_values(idx + ["jenis", "tahun2"])
    lab = d["lapangan_usaha"].fillna("")
    sub = d[lab.str.contains(r"pertambang|penggalian|batu ?bara|minyak|gas bumi|bijih", case=False)].drop(columns=["judul"])
    punya = set(g.loc[~rusak, "domain"])
    tanpa = d[~d["domain"].isin(punya)].drop_duplicates("domain")[idx]
    ket = pd.DataFrame({"keterangan": [
        "Sumber: API resmi BPS (webapi.bps.go.id), domain BPS tiap kabupaten/kota; tabel 'PDRB Atas Dasar Harga Berlaku/Konstan Menurut Lapangan Usaha'.",
        "Satuan lembar ADHB/ADHK: MILIAR rupiah (diseragamkan dari satuan asli juta/miliar). ADHB = harga berlaku, ADHK = harga konstan 2010.",
        "KOREKSI SATUAN: tiap kab dibandingkan dgn angka NASIONAL BPS 2026 (satuan pasti); bila ~1.000x lipat (tabel menulis 'miliar' padahal juta), seluruh seri dikalikan faktor - lihat lembar koreksi_satuan.",
        "porsi_tambang_ADHB = PDRB pertambangan / total PDRB (harga berlaku); 0,5 = 50%.",
        "Tahun < 2010 (sedikit kabupaten) berasal dari tabel lama; Seri 2010 dimulai 2010. Tahun terakhir umumnya angka sementara (*).",
        "CEK MUTU: angka yang lebih besar dari total PDRB kabupaten itu DIKOSONGKAN & dicatat di lembar 'ditandai' (kesalahan tabel sumber BPS).",
        "Kabupaten yang di API hanya punya tabel TRIWULANAN: angka tahunan = jumlah 4 triwulan (tahun lengkap saja) - lihat lembar sumber_angka.",
        "Sebagian kabupaten (mis. Lahat, Lampung Barat) di API hanya punya rincian sektor 2026 / 3 kelompok besar -> lihat lembar tanpa_histori_tambang.",
        "Papua: domain BPS masih memakai kode LAMA (mis. Mimika 9412) -> provinsi tertulis Papua/Papua Barat (sebelum pemekaran 2022).",
        f"Disusun: {datetime.now():%Y-%m-%d %H:%M} WIB"]})
    out = Path.home() / "Downloads" / f"PDRB_Pertambangan_KabKota_Histori_{datetime.now():%Y-%m-%d}.xlsx"
    try:
        open(out, "ab").close()
    except PermissionError:                                  # file sedang dibuka di Excel -> nama lain
        out = out.with_name(out.stem + f"_{datetime.now():%H%M}.xlsx")
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        for nama, x in lembar.items():
            x.to_excel(w, sheet_name=nama, index=False)
        ditandai.to_excel(w, sheet_name="ditandai", index=False)
        koreksi.join(d.drop_duplicates("domain").set_index("domain")[["provinsi", "kabupaten_kota"]], on="domain").to_excel(w, sheet_name="koreksi_satuan", index=False)
        g[idx + ["jenis", "tahun2", "nilai", "sumber"]].to_excel(w, sheet_name="sumber_angka", index=False)
        sub.to_excel(w, sheet_name="subsektor_mentah", index=False)
        tanpa.to_excel(w, sheet_name="tanpa_histori_tambang", index=False)
        pd.DataFrame({"tidak_ditemukan": gagal}).to_excel(w, sheet_name="tidak_ditemukan", index=False)
        ket.to_excel(w, sheet_name="keterangan", index=False)
    a = lembar["ADHB_pertambangan"]
    th = [c for c in a.columns if isinstance(c, (int,)) or str(c).isdigit()]
    print(f"💾 {out}")
    print(f"   ADHB: {len(a)} kab/kota; per tahun: {a[th].notna().sum().to_dict()}")
    print(f"   ditandai: {ditandai['masalah'].value_counts().to_dict()}; tanpa histori tambang: {len(tanpa)}; tidak ditemukan: {len(gagal)}")
    return out


if __name__ == "__main__":
    gf = FOLDER / "gagal.txt"
    buat(pd.read_parquet(FOLDER / "semua.parquet"), gf.read_text(encoding="utf-8").splitlines() if gf.exists() else [])

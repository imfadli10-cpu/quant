"""
HISTORI PDRB MENURUT LAPANGAN USAHA per KABUPATEN/KOTA (tahunan, Seri 2010) dari API resmi BPS, domain tiap kab/kota.
Di API nasional (domain 0000) PDRB per kab/kota menurut sektor baru ada 2026 (var 2775/2776); histori tahunan tersimpan di domain
BPS masing-masing kab/kota dengan var_id BERBEDA-BEDA -> variabel dicari dari JUDUL ('PDRB Atas Dasar Harga Berlaku/Konstan ... Lapangan
Usaha', bukan triwulanan/distribusi/laju/per kapita).
SIMPAN: data/bps_kabkota/<domain>.parquet (cache, bisa dilanjutkan) -> gabungan data/bps_kabkota/semua.parquet + HF raw/bps_kabkota/semua.parquet
        + Excel di Downloads: lembar pertambangan ADHB & ADHK (1 baris per kab/kota, kolom per tahun), subsektor tambang, daftar gagal.
Cara pakai: python unduh_pdrb_kabkota_histori.py  |  --tes (3 domain)  |  --tanpa-upload
"""
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

KUNCI = Path("kunci_bps.txt").read_text().strip()
API = "https://webapi.bps.go.id/v1/api"
TES = "--tes" in sys.argv
FOLDER = Path("data/bps_kabkota")
FOLDER.mkdir(parents=True, exist_ok=True)
POLA = {"ADHB": re.compile(r"PDRB\b.*?(Atas Dasar Harga Berlaku|ADHB).*Lapangan Usaha", re.I),
        "ADHK": re.compile(r"PDRB\b.*?(Atas Dasar Harga Konstan|ADHK).*Lapangan Usaha", re.I)}
BUANG = re.compile(r"triwulan|distribusi|laju|per ?kapita|implisit|sumber pertumbuhan|seri 2000|kontribusi|peran", re.I)
TAMBANG = re.compile(r"pertambang|penggalian|batu ?bara|minyak|gas bumi|bijih|lignit|panas bumi", re.I)
PROV_BARU = {"92": "Papua Barat Daya", "95": "Papua Selatan", "96": "Papua Tengah", "97": "Papua Pegunungan"}


def minta(jalur, params):
    for coba in range(5):
        try:
            r = requests.get(f"{API}/{jalur}", params={**params, "key": KUNCI}, timeout=90)
            if r.status_code == 429:
                time.sleep(20 * (coba + 1))
                continue
            return r.json()
        except (requests.RequestException, ValueError):
            time.sleep(10 * (coba + 1))
    return None


def semua_halaman(params):
    out, p = [], 1
    while True:
        j = minta("list", {**params, "page": p})
        if not j or j.get("data-availability") != "available":
            return out
        out += j["data"][1]
        if p >= j["data"][0].get("pages", 1):
            return out
        p += 1


TOLAK = re.compile(r"distribusi|laju|per ?kapita|implisit|sumber pertumbuhan|seri 2000|kontribusi|peran|indeks|pertumbuhan|"
                   r"3 sektor|pengeluaran|persen", re.I)
SEKTOR = re.compile(r"pertanian|pertambangan|industri pengolahan|konstruksi", re.I)


def satuan_dari(unit, judul):
    u = str(unit or "").strip()
    if u and u.lower() not in ("none", "nan", "null", "-"):
        return u
    m = re.search(r"(ribu|juta|mil+[iy]ar|triliun)\s*rupiah", judul, re.I)
    return m.group(0) if m else None


def kandidat(daftar, jenis):
    """Urutan: tahunan khusus jenis -> tabel gabungan (ADHB & ADHK di turvar) -> TRIWULANAN khusus jenis."""
    pola = POLA[jenis]
    ok = [v for v in daftar if not TOLAK.search(v["title"])]
    urut = lambda v: (0 if "2010" in v["title"] else 1, 0 if "17 Kategori" in v["title"] else 1, len(v["title"]))
    tahunan = sorted([v for v in ok if pola.search(v["title"]) and not re.search("triwulan", v["title"], re.I)], key=urut)
    campur = sorted([v for v in ok if re.search(r"(PDRB|Produk Domestik Regional Bruto).*Lapangan Usaha", v["title"], re.I)
                     and not re.search(r"triwulan|harga berlaku|harga konstan|ADH[BK]", v["title"], re.I)], key=urut)
    triw = sorted([v for v in ok if re.search("triwulan", v["title"], re.I) and
                   re.search("Berlaku|ADHB" if jenis == "ADHB" else "Konstan|ADHK", v["title"], re.I)], key=urut)
    return [("tahunan", v) for v in tahunan] + [("campur", v) for v in campur] + [("triwulanan", v) for v in triw]


def ambil_var(dom, v, jenis, bentuk):
    th = semua_halaman({"model": "th", "domain": dom["domain_id"], "var": v["var_id"]})
    kode, baris = [x["th_id"] for x in th], []
    for i in range(0, len(kode), 3):
        j = minta("list", {"model": "data", "domain": dom["domain_id"], "var": v["var_id"], "th": ";".join(map(str, kode[i:i + 3]))})
        if not j or j.get("data-availability") != "available":
            continue
        isi = j.get("datacontent") or {}
        vervar, turvar = j.get("vervar") or [], j.get("turvar") or [{"val": 0, "label": ""}]
        # label sektor kadang ada di turvar, bukan vervar -> tukar
        tukar = not any(SEKTOR.search(str(x["label"])) for x in vervar) and any(SEKTOR.search(str(x["label"])) for x in turvar)
        for vv in vervar:
            for tv in turvar:
                for t in j.get("tahun") or []:
                    for tt in j.get("turtahun") or [{"val": 0, "label": ""}]:
                        k = f"{vv['val']}{v['var_id']}{tv['val']}{t['val']}{tt['val']}"
                        if k not in isi:
                            continue
                        lu, lain = (tv, vv) if tukar else (vv, tv)
                        lain_lab = str(lain["label"]).strip()
                        if bentuk == "campur":     # ADHB & ADHK di dimensi lain: ambil yang sesuai jenis saja
                            if not re.search("erlaku|ADHB" if jenis == "ADHB" else "onstan|ADHK", lain_lab, re.I):
                                continue
                        baris.append({"domain": str(dom["domain_id"]), "kabupaten_kota": dom["domain_name"], "jenis": jenis,
                                      "bentuk": bentuk, "var_id": str(v["var_id"]), "judul": v["title"],
                                      "satuan": satuan_dari(v.get("unit"), v["title"]),
                                      "lapangan_usaha": re.sub(r"<[^>]+>", "", str(lu["label"])).strip(),
                                      "kode_lapangan_usaha": str(lu["val"]), "turvar": lain_lab,
                                      "tahun": str(t["label"]).strip(), "periode": str(tt["label"]).strip(),
                                      "nilai": pd.to_numeric(isi[k], errors="coerce")})
        time.sleep(0.3)
    if not baris or not any(SEKTOR.search(b["lapangan_usaha"]) for b in baris):
        return []
    if re.search("persen|%", str(baris[0]["satuan"] or ""), re.I):
        return []
    return baris


def satu_domain(dom):
    f = FOLDER / f"{dom['domain_id']}.parquet"
    if f.exists():
        return pd.read_parquet(f), None
    daftar = semua_halaman({"model": "var", "domain": dom["domain_id"], "keyword": "PDRB"})
    baris = []
    for jenis in ("ADHB", "ADHK"):
        terbaik = []
        for bentuk, v in kandidat(daftar, jenis):
            if terbaik and terbaik[0]["bentuk"] != "triwulanan":
                break
            b = ambil_var(dom, v, jenis, bentuk)
            if not b:
                continue
            if bentuk != "triwulanan":              # tahunan/campur pertama yang LOLOS cek (sektor ada, bukan persen) dipakai
                terbaik = b
                break
            if len({x["tahun"] for x in b}) > len({x["tahun"] for x in terbaik}):
                terbaik = b                         # triwulanan: pilih tabel dgn tahun TERBANYAK
        baris += terbaik
    if not baris:
        return None, f"{dom['domain_id']} {dom['domain_name']}: tidak ada tabel PDRB lapangan usaha (rupiah) yang lolos cek ({len(daftar)} var PDRB)"
    d = pd.DataFrame(baris).drop_duplicates(["jenis", "lapangan_usaha", "tahun", "periode"])
    d.to_parquet(f, index=False)
    return d, None


kab = [x for x in (minta("domain", {"type": "kab"}) or {}).get("data", [None, []])[1]]
pv = minta("domain", {"type": "prov"})["data"][1]
peta_prov = {str(x["domain_id"])[:2]: x["domain_name"] for x in pv} | PROV_BARU
print(f"{len(kab)} domain kab/kota")
if TES:
    kab = [x for x in kab if str(x["domain_id"]) in ("6402", "6403", "1405", "9412", "1604", "1114", "3320", "1801")] or kab[:3]
hasil, gagal, n0 = [], [], time.time()
with ThreadPoolExecutor(4) as ex:
    for i, (d, err) in enumerate(ex.map(satu_domain, kab), 1):
        if d is not None:
            hasil.append(d)
        if err:
            gagal.append(err)
        if i % 25 == 0:
            print(f"   ... {i}/{len(kab)} domain ({time.time() - n0:.0f} dtk), gagal {len(gagal)}", flush=True)
d = pd.concat(hasil, ignore_index=True)
d["provinsi"] = d["domain"].str[:2].map(peta_prov)
s = d["satuan"].fillna("").str.lower()
faktor = pd.Series(float("nan"), index=d.index)
faktor[s.str.contains("mil+[iy]ar")] = 1.0
faktor[s.str.contains("juta")] = 1e-3
faktor[s.str.contains("ribu")] = 1e-6
faktor[s.str.contains("triliun|trilyun")] = 1e3
d["nilai_miliar_rp"] = d["nilai"] * faktor
print(f"   satuan tak dikenal (nilai_miliar_rp kosong): {d.loc[faktor.isna(), 'satuan'].value_counts(dropna=False).to_dict()}")
d["tahun_angka"] = pd.to_numeric(d["tahun"].str.extract(r"(\d{4})")[0], errors="coerce").astype("Int64")
for k in ("domain", "kabupaten_kota", "jenis", "var_id", "judul", "satuan", "lapangan_usaha", "kode_lapangan_usaha", "turvar", "tahun",
          "periode", "provinsi", "bentuk"):
    d[k] = d[k].astype("string")
d.to_parquet(FOLDER / "semua.parquet", index=False)
print(f"✅ {d['domain'].nunique()} kab/kota, {len(d):,} baris, tahun {d['tahun_angka'].min()}..{d['tahun_angka'].max()}; gagal {len(gagal)}")
for g in gagal[:20]:
    print("   ⚠️", g)

# --- Excel pertambangan (aturan & cek mutu di buat_excel_pdrb_kabkota.py) ---
(FOLDER / "gagal.txt").write_text(chr(10).join(gagal), encoding="utf-8")
from buat_excel_pdrb_kabkota import buat
buat(d, gagal)

if not TES and "--tanpa-upload" not in sys.argv:
    from huggingface_hub import HfApi
    tok = Path("kunci_hf.txt").read_text().strip()
    HfApi(token=tok).upload_file(path_or_fileobj=str(FOLDER / "semua.parquet"), path_in_repo="raw/bps_kabkota/semua.parquet",
                                 repo_id="fadli-sparks/quant-data", repo_type="dataset", commit_message="BPS kab/kota: PDRB lapangan usaha tahunan")
    print("☁️  raw/bps_kabkota/semua.parquet di gudang")

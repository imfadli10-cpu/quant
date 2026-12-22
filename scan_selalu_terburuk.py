"""Scan SEMUA tabel dinamis BPS pusat (domain 0000): cari provinsi yang SELALU terendah / SELALU tertinggi tiap tahun 2020-2025
untuk setiap kombinasi turvar x turtahun. Respons API di-cache di data/bps_cache/ (bisa dilanjutkan).
Output: data/scan_selalu_terburuk.csv"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from ambil_api_bps import api, bersih  # noqa: E402

CACHE = Path("data/bps_cache")
CACHE.mkdir(parents=True, exist_ok=True)
TH = list(range(2020, 2026))


def ambil(nama, **q):
    f = CACHE / f"{nama}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    for _ in range(4):
        try:
            j = api("list", domain="0000", **q)
            f.write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")
            return j
        except Exception:
            import time
            time.sleep(5)
    return None


def prov_rows(vervar):
    o = []
    for x in vervar:
        try:
            v = int(x["val"])
        except Exception:
            continue
        if 1100 <= v <= 9700 and v % 100 == 0:
            o.append((x["val"], bersih(x["label"])))
    return o


def satu(var):
    t = ambil(f"th_{var}", model="th", var=var)
    try:
        d = t["data"][1]
    except Exception:
        return []
    ths = {int(x["th"]): str(x["th_id"]) for x in d if str(x["th"]).isdigit()}
    if not all(y in ths for y in TH):
        return []
    js = {y: ambil(f"d_{var}_{y}", model="data", var=var, th=ths[y]) for y in TH}
    if any(j is None or not j.get("datacontent") for j in js.values()):
        return []
    hasil = []
    j0 = js[2025]
    for tv in j0.get("turvar", []):
        for tt in j0.get("turtahun", []):
            per = {}
            for y in TH:
                j = js[y]
                C = j["datacontent"]
                rows = prov_rows(j["vervar"])
                s = {}
                for val, lab in rows:
                    c = C.get(f"{val}{var}{tv['val']}{ths[y]}{tt['val']}")
                    try:
                        s[lab.upper()] = float(c)
                    except Exception:
                        pass
                per[y] = pd.Series(s)
            if any(len(per[y]) < 30 or per[y].nunique() < 10 for y in TH):
                continue
            mn = [per[y].idxmin() for y in TH]
            mx = [per[y].idxmax() for y in TH]
            for arah, ls in (("terendah", mn), ("tertinggi", mx)):
                if len(set(ls)) == 1:
                    p = ls[0]
                    gap = [abs(per[y].sort_values(ascending=arah == "terendah").iloc[1] - per[y][p]) for y in TH]
                    hasil.append({"var": var, "turvar": bersih(tv["label"]), "turtahun": bersih(tt["label"]), "arah": arah, "provinsi": p,
                                  "nilai": [round(per[y][p], 2) for y in TH], "selisih_ke_2": [round(g, 2) for g in gap],
                                  "indonesia_rata2": [round(per[y].mean(), 2) for y in TH]})
    return hasil


if __name__ == "__main__":
    allv = json.load(open("data/bps_var_0000.json", encoding="utf-8"))
    judul = {v["var_id"]: v["title"] for v in allv}
    out = []
    with ThreadPoolExecutor(6) as ex:
        for i, h in enumerate(ex.map(satu, list(judul))):
            out += h
            if i % 100 == 0:
                print(i, len(out), flush=True)
    df = pd.DataFrame(out)
    df["judul"] = df["var"].map(judul)
    df.to_csv("data/scan_selalu_terburuk.csv", index=False)
    print("selesai", len(df))

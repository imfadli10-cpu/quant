"""Ambil tabel dinamis BPS pusat (domain 0000) -> DataFrame wilayah x tahun. Kunci API: kunci_bps.txt / BPS_KEY (lewat alat_kesra/pub.py)."""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "alat_kesra"))
from pub import api  # noqa: E402

bersih = lambda s: re.sub(r"<[^>]+>", "", str(s)).strip()


def tabel(var, pilih_turvar, pilih_turtahun, tahun, domain="0000"):
    d = api("list", model="th", domain=domain, var=var)["data"][1]
    ths = {str(x["th_id"]): int(x["th"]) for x in d if str(x["th"]).isdigit() and int(x["th"]) in tahun}
    o = {}
    for tid, th in ths.items():
        j = api("list", model="data", domain=domain, var=var, th=tid)
        C = j.get("datacontent") or {}
        tv = [x for x in j["turvar"] if pilih_turvar(bersih(x["label"]))]
        tt = [x for x in j["turtahun"] if pilih_turtahun(bersih(x["label"]))]
        assert len(tv) == 1 and len(tt) == 1, (var, th, [bersih(x["label"]) for x in j["turvar"]], [bersih(x["label"]) for x in j["turtahun"]])
        for x in j["vervar"]:
            c = C.get(f"{x['val']}{var}{tv[0]['val']}{tid}{tt[0]['val']}")
            if c is not None:
                o[(bersih(x["label"]), th)] = c
    return pd.Series(o).unstack()

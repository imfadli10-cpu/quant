"""
RISET #68: "FEARS INDONESIA" (Da-Engelberg-Gao 2015) dari pembaca Wikipedia bahasa Indonesia -> keranjang 30 likuid IDX 2 hari sesudahnya, LATIH
Pra-registrasi: docs/prareg_68_fears_wiki.md (di-commit SEBELUM hubungan FEARS-return dilihat).
FEARS_REL_d (kelompok 'takut' - investasi/konsumen; Δ log harian, tanpa efek hari-minggu, dipotong 5%, baku; statistik <= 2018)
-> return tutup T1 -> tutup T3 (T1 = hari bursa pertama > d). U1 t Newey-West 2 lag, |t| > 3 dua arah.
Uji kode: --tes-tiruan (+0,3% x FEARS_REL) / --tes-kosong / --potong-data (IDENTIK). Data uji 2019+ DIKUNCI.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BATAS = pd.Timestamp("2018-12-31")
TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
TES = TES_TIRUAN or TES_KOSONG
POTONG = "--potong-data" in sys.argv

if POTONG:
    _baca = pd.read_parquet

    def _terpotong(*a, **k):
        d = _baca(*a, **k)
        if isinstance(d.index, pd.DatetimeIndex):
            d = d[d.index <= BATAS]
        for c in ("tanggal", "Date"):
            if c in d.columns and pd.api.types.is_datetime64_any_dtype(d[c]):
                d = d[d[c] <= BATAS]
        return d
    pd.read_parquet = _terpotong


def ols_nw(y, x, lag):
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    XtXi = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lag + 1):
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += (1 - L / (lag + 1)) * (G + G.T)
    V = XtXi @ S @ XtXi
    return b[1], b[1] / np.sqrt(V[1, 1])


# ---- FEARS
w = pd.read_parquet("data/raw/histori/wiki_ekonomi/semua.parquet")
v = w.pivot_table(index="tanggal", columns="artikel", values="pembaca")
kel = w.drop_duplicates("artikel").set_index("artikel")["kelompok"]
dl = np.log1p(v).diff()
latih = dl.index <= BATAS
dow = dl.index.day_of_week
rata_dow = dl[latih].groupby(dow[latih]).mean()
dl = dl - rata_dow.loc[dow].values
lo, hi = dl[latih].quantile(0.05), dl[latih].quantile(0.95)
dl = dl.clip(lo, hi, axis=1)
z = dl / dl[latih].std()
takut = [a for a in z.columns if kel[a] == "takut"]
lain = [a for a in z.columns if kel[a] in ("investasi", "konsumen")]
FEARS = z[takut].mean(axis=1)
REL = FEARS - z[lain].mean(axis=1)

# ---- keranjang 30
kode15 = Path("riset_15_ramadan.py").read_text(encoding="utf-8").split("# ===== Label kalender =====")[0]
ns, simpan = {}, sys.argv
sys.argv = [sys.argv[0]]
exec(compile(kode15, "riset_15_bagian", "exec"), ns)
sys.argv = simpan
rk = ns["ret_keranjang"].dropna()
hari = rk.index
kum = np.concatenate([[1.0], np.cumprod(1 + rk.values)])      # kum[k+1] = indeks s/d hari k

baris = []
for k, d in enumerate(hari):
    if d < pd.Timestamp("2015-07-03") or k + 3 >= len(hari) or hari[k + 3] > BATAS:
        continue
    if d not in REL.index or not np.isfinite(REL[d]):
        continue
    baris.append({"d": d, "rel": REL[d], "mentah": FEARS[d],
                  "maju": kum[k + 4] / kum[k + 2] - 1,           # tutup T1 (k+1) -> tutup T3 (k+3)
                  "sama": kum[k + 2] / kum[k + 1] - 1})         # tutup d -> tutup T1 (tak bisa ditransaksikan)
x = pd.DataFrame(baris).set_index("d")
if TES:
    acak = np.random.default_rng(68)
    x["maju"] = (0.003 * x["rel"] / x["rel"].std() if TES_TIRUAN else 0) + acak.normal(0, 0.015, len(x))   # +0,3% per 1 SB (adendum)
    print(f"🧪 MODE TES: return T1->T3 PALSU {'+0,3% per 1 sb FEARS_REL + derau' if TES_TIRUAN else 'derau saja'}")
print("🔒 Data uji 2019+ DIKUNCI.\n")
b, t = ols_nw(x["maju"].values, x["rel"].values, 2)
p = len(x) // 2
b1, t1 = ols_nw(x["maju"].values[:p], x["rel"].values[:p], 2)
b2, t2 = ols_nw(x["maju"].values[p:], x["rel"].values[p:], 2)
print(f"   {len(x)} hari ({x.index.min():%Y-%m-%d}..{x.index.max():%Y-%m-%d}); {len(takut)} artikel takut, {len(lain)} pembanding; "
      f"korelasi FEARS mentah vs REL {x['mentah'].corr(x['rel']):+.2f}")
print(f"   U1 return T1->T3 per +1 FEARS_REL: {b:+.3%}  t NW {t:+.2f}  (paruh {t1:+.1f}/{t2:+.1f})")
if not TES:
    bs, ts = ols_nw(x["sama"].values, x["rel"].values, 1)
    bm, tm = ols_nw(x["maju"].values, x["mentah"].values, 2)
    print(f"   info hari itu (tutup d->T1, tak bisa ditransaksikan): {bs:+.3%} t {ts:+.2f} | FEARS mentah -> T1->T3: {bm:+.3%} t {tm:+.2f}")
print(f"\n   KEPUTUSAN #68 (|t| > 3): {'✅ U1' if abs(t) > 3 else '❌ tidak lolos'}")

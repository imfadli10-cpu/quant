"""
RISET #69: ARUS ASING MINGGUAN pasar saham (siaran pers BI, Senin-Kamis) -> keranjang 30 likuid minggu berikutnya; LATIH 2020-03..2022-12
Pra-registrasi: docs/prareg_69_arus_asing_mingguan.md (di-commit SEBELUM hubungan arus-return dilihat). Uji 2023+ DIKUNCI.
Z = mingguan_saham / sb latih (dibatasi +-3). Masuk tutup hari bursa pertama SESUDAH tanggal rilis (Jumat dilewati), keluar +5 hari bursa.
U1 kemiringan ~ Z, t NW 1 lag, |t| > 3 dua arah. Info: minggu sama (Senin-Kamis), autokorelasi, total, paruh.
Uji kode: --tes-tiruan (+0,5% x Z) / --tes-kosong / --potong-data (IDENTIK).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BATAS = pd.Timestamp("2022-12-31")
TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
TES = TES_TIRUAN or TES_KOSONG
POTONG = "--potong-data" in sys.argv

if POTONG:
    _baca = pd.read_parquet

    def _terpotong(*a, **k):
        d = _baca(*a, **k)
        if isinstance(d.index, pd.DatetimeIndex):
            d = d[d.index <= BATAS]
        for c in ("tanggal", "Date", "tanggal_rilis"):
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


A = pd.read_parquet("data/raw/histori/bi_aliran_asing/angka.parquet")
w = A.pivot_table(index="tanggal_rilis", columns="kunci", values="nilai", aggfunc="first").sort_index()
kode15 = Path("riset_15_ramadan.py").read_text(encoding="utf-8").split("# ===== Label kalender =====")[0]
ns, simpan = {}, sys.argv
sys.argv = [sys.argv[0]]
exec(compile(kode15, "riset_15_bagian", "exec"), ns)
sys.argv = simpan
rk = ns["ret_keranjang"].dropna()
hari = rk.index
kum = np.concatenate([[1.0], np.cumprod(1 + rk.values)])       # kum[k+1] = indeks s/d hari k

baris = []
for d in w.index:
    k1 = hari.searchsorted(d, side="right")                    # hari bursa pertama SESUDAH tanggal rilis
    k2 = k1 + 5
    if k2 >= len(hari) or hari[k2] > BATAS:
        continue
    kj = hari.searchsorted(d - pd.Timedelta(days=7), side="right") - 1    # tutup terakhir <= Jumat minggu lalu
    kk = hari.searchsorted(d) - 1                                          # tutup terakhir sebelum Jumat rilis (~Kamis)
    baris.append({"d": d, "F": w.at[d, "mingguan_saham"], "Ftot": w.at[d, "mingguan_total"] if "mingguan_total" in w else np.nan,
                  "maju": kum[k2 + 1] / kum[k1 + 1] - 1,
                  "sama": kum[kk + 1] / kum[kj + 1] - 1 if kj >= 0 else np.nan})
x = pd.DataFrame(baris).set_index("d").dropna(subset=["F"])
sb = x["F"].std()
x["Z"] = (x["F"] / sb).clip(-3, 3)
x["Ztot"] = (x["Ftot"] / x["Ftot"].std()).clip(-3, 3)
if TES:
    acak = np.random.default_rng(69)
    x["maju"] = (0.005 * x["Z"] if TES_TIRUAN else 0) + acak.normal(0, 0.025, len(x))
    print(f"🧪 MODE TES: return minggu depan PALSU {'+0,5% x Z + derau' if TES_TIRUAN else 'derau saja'}")
print("🔒 Data uji 2023+ DIKUNCI.\n")
b, t = ols_nw(x["maju"].values, x["Z"].values, 1)
p = len(x) // 2
_, t1 = ols_nw(x["maju"].values[:p], x["Z"].values[:p], 1)
_, t2 = ols_nw(x["maju"].values[p:], x["Z"].values[p:], 1)
print(f"   {len(x)} minggu ({x.index.min():%Y-%m-%d}..{x.index.max():%Y-%m-%d}); sb arus saham {sb:.2f} T/mg; autokorelasi Z {x['Z'].autocorr():+.2f}")
print(f"   U1 keranjang 30 minggu berikutnya per +1 z: {b:+.3%}  t NW {t:+.2f}  (paruh {t1:+.1f}/{t2:+.1f})")
if not TES:
    s = x.dropna(subset=["sama"])
    bs, ts = ols_nw(s["sama"].values, s["Z"].values, 1)
    xt = x.dropna(subset=["Ztot"])
    bt, tt = ols_nw(xt["maju"].values, xt["Ztot"].values, 1)
    print(f"   info minggu SAMA (Senin-Kamis): {bs:+.3%} t {ts:+.2f} | arus TOTAL -> minggu depan {bt:+.3%} t {tt:+.2f}")
print(f"\n   KEPUTUSAN #69 (|t| > 3): {'✅ U1' if abs(t) > 3 else '❌ tidak lolos'}")

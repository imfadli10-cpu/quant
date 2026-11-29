"""
RISET #66: NERACA AIR WILAYAH KEBUN SAWIT (14 titik ERA5) -> keranjang saham sawit IDX - pasar, 6 bulan berikutnya, data LATIH
Pra-registrasi: docs/prareg_66_kekeringan_sawit.md (6c5e3a4, di-commit SEBELUM histori hujan selesai & return dilihat).
D[m] = rata-rata 12 bulan anomali baku neraca air (hujan - ET0) 14 titik (statistik iklim 1990-2018); masuk awal bulan m+2, tahan 6 bulan.
U1 kemiringan (sawit - pasar) ~ D, t = min(|NW 6 lag|, |OLS tanpa tumpang tindih|) dgn tanda. |t| > 3 dua arah.
Uji kode: --tes-tiruan (-3% x D) / --tes-kosong / --potong-data (IDENTIK). Data uji 2019+ DIKUNCI.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BATAS = pd.Timestamp("2018-12-31")
TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
TES = TES_TIRUAN or TES_KOSONG
POTONG = "--potong-data" in sys.argv
SAWIT = ["AALI", "LSIP", "SGRO", "SIMP", "BWPT"]
TAHAN = 6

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


def jadi_tanggal(x):
    t = pd.DatetimeIndex(pd.to_datetime(x))
    return (t.tz_localize(None) if t.tz is not None else t).normalize().astype("datetime64[ns]")


def ols(y, x, lag=0):
    """kemiringan & t; lag > 0 = Newey-West (Bartlett)."""
    X = np.column_stack([np.ones(len(x)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    XtXi = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lag + 1):
        w = 1 - L / (lag + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += w * (G + G.T)
    V = XtXi @ S @ XtXi
    return b[1], b[1] / np.sqrt(V[1, 1])


# ---- sinyal kekeringan
h = pd.read_parquet("data/raw/histori/hujan_komoditas/semua.parquet")
h = h[h["komoditas"] == "sawit"].copy()
h["bulan"] = h["tanggal"].dt.to_period("M")
nb = h.assign(neraca=h["hujan_mm"] - h["et0_mm"]).groupby(["titik", "bulan"])["neraca"].sum().unstack(0)
nb = nb[nb.index <= pd.Period("2018-12", "M")] if POTONG else nb
iklim = nb[nb.index <= pd.Period("2018-12", "M")]
mo = nb.index.month
rata = iklim.groupby(iklim.index.month).mean()
sb = iklim.groupby(iklim.index.month).std()
A = ((nb - rata.loc[mo].values) / sb.loc[mo].values).mean(axis=1)
D = A.rolling(12, min_periods=12).mean()

# ---- return bulanan (awal bulan -> awal bulan)
adj = {}
for k in SAWIT:
    d = pd.read_parquet(f"data/raw/harga_idx/{k}.parquet", columns=["Adj Close"])
    d.index = jadi_tanggal(d.index)
    adj[k] = d["Adj Close"][~d.index.duplicated(keep="last")]
adj = pd.DataFrame(adj).sort_index()
from bersih_idx import bersihkan
adj = bersihkan(adj)
kode15 = Path("riset_15_ramadan.py").read_text(encoding="utf-8").split("# ===== Label kalender =====")[0]
ns, simpan = {}, sys.argv
sys.argv = [sys.argv[0]]
exec(compile(kode15, "riset_15_bagian", "exec"), ns)
sys.argv = simpan
rk = ns["ret_keranjang"].dropna()
hari = rk.index
pasar = (1 + rk).cumprod()
adj = adj.reindex(hari).ffill(limit=5)
awal = pd.Series(hari, index=hari).groupby(hari.to_period("M")).min()

baris = []
for m in D.dropna().index:
    b0, b1 = m + 2, m + 2 + TAHAN
    if b0 not in awal.index or b1 not in awal.index or awal[b1] > BATAS:
        continue
    t0, t1 = awal[b0], awal[b1]
    rs = (adj.loc[t1] / adj.loc[t0] - 1).dropna()
    if len(rs) < 2:                                   # adendum SEBELUM data asli: >= 2 saham (AALI & LSIP sejak 2002; SGRO 2007)
        continue
    baris.append({"m": m, "D": D[m], "y": rs.mean() - (pasar[t1] / pasar[t0] - 1), "n": len(rs)})
d = pd.DataFrame(baris).set_index("m")
if TES:
    acak = np.random.default_rng(66)
    d["y"] = (-0.03 * d["D"] if TES_TIRUAN else 0) + acak.normal(0, 0.15, len(d))
    print(f"🧪 MODE TES: return sawit-pasar 6 bln PALSU {'-3% x D + derau' if TES_TIRUAN else 'derau saja'}")
print("🔒 Data uji 2019+ DIKUNCI.\n")
b_nw, t_nw = ols(d["y"].values, d["D"].values, lag=TAHAN)
dn = d[[p.ordinal % TAHAN == 0 for p in d.index]]
b_no, t_no = ols(dn["y"].values, dn["D"].values)
t_pakai = t_nw if abs(t_nw) < abs(t_no) else t_no
print(f"   {len(d)} jendela ({d.index.min()} .. {d.index.max()}), tanpa tumpang tindih {len(dn)}; median {d['n'].median():.0f} saham sawit")
print(f"   sinyal D: sb {d['D'].std():.2f}; terkering " + ", ".join(f"{p} {v:+.2f}" for p, v in D[D.index <= pd.Period('2018-12', 'M')].nsmallest(4).items()))
print(f"   U1 (sawit − pasar, 6 bln) per +1 D: NW {b_nw:+.2%} t {t_nw:+.2f} | tanpa tumpang tindih {b_no:+.2%} t {t_no:+.2f} -> t dipakai {t_pakai:+.2f}")
if not TES:
    cpo = pd.read_parquet("data/raw/makro/PPOILUSDM.parquet")
    cpo = cpo.iloc[:, 0] if isinstance(cpo, pd.DataFrame) else cpo
    cpo.index = pd.DatetimeIndex(cpo.index).to_period("M")
    x = [(D[m], np.log(cpo[m + 2 + TAHAN - 1] / cpo[m + 1])) for m in d.index if (m + 1) in cpo.index and (m + 1 + TAHAN) in cpo.index]
    x = np.array(x)
    bc, tc = ols(x[:, 1], x[:, 0], lag=TAHAN)
    print(f"   info mekanisme: log harga CPO IMF 6 bln per +1 D {bc:+.2%} (t NW {tc:+.2f}; dugaan negatif = kering -> CPO naik)")
    oni = pd.read_parquet("data/raw/iklim/oni.parquet")
    print(f"   info kewajaran: kolom ONI {list(oni.columns)[:4]}")
print(f"\n   KEPUTUSAN #66 (|t| > 3): {'✅ U1' if abs(t_pakai) > 3 else '❌ tidak lolos'}")

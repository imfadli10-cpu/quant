"""
RISET #67: HUJAN DI WILAYAH TAMBANG SENDIRI -> abnormal return saham tambang bulan berikutnya (penampang, Fama-MacBeth), data LATIH
Pra-registrasi: docs/prareg_67_hujan_tambang.md (70aeaa1; peta saham->titik ditetapkan SEBELUM data dilihat).
z hujan bulan m (statistik iklim 1990-2018) -> return tgl >=10 bulan m+1 .. tgl >=10 bulan m+2, abnormal vs keranjang 30.
U1 FM kemiringan abnormal ~ z | U2 basah (z>+1) - kering (z<0). |t| > 3 dua arah.
Uji kode: --tes-tiruan (-2% x z) / --tes-kosong / --potong-data (IDENTIK). Data uji 2019+ DIKUNCI.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BATAS = pd.Timestamp("2018-12-31")
TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
TES = TES_TIRUAN or TES_KOSONG
POTONG = "--potong-data" in sys.argv
PETA = {"ADRO": ["kalsel_tabalong"], "PTBA": ["sumsel_muaraenim"], "BUMI": ["kaltim_sangatta", "kalsel_tanbu"], "ITMG": ["kaltim_kukar"],
        "INDY": ["kaltim_kukar"], "HRUM": ["kaltim_kukar"], "BSSR": ["kaltim_kutim"], "GEMS": ["kalsel_tabalong"], "TOBA": ["kaltim_kukar"],
        "KKGI": ["kaltim_kukar"], "MBAP": ["kaltim_kukar"], "DOID": ["kaltim_berau", "kalsel_tanbu", "kaltim_kukar"],
        "INCO": ["sulsel_sorowako"], "ANTM": ["sultra_kolaka", "malut_weda"], "NCKL": ["malut_obi"], "MBMA": ["sulteng_morowali"],
        "TINS": ["babel_bangka"]}
BATUBARA = {"ADRO", "PTBA", "BUMI", "ITMG", "INDY", "HRUM", "BSSR", "GEMS", "TOBA", "KKGI", "MBAP", "DOID"}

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


def t_rata(x):
    x = pd.Series(x).dropna()
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan


def jadi_tanggal(x):
    t = pd.DatetimeIndex(pd.to_datetime(x))
    return (t.tz_localize(None) if t.tz is not None else t).normalize().astype("datetime64[ns]")


# ---- z hujan bulanan per titik -> per saham
h = pd.read_parquet("data/raw/histori/hujan_komoditas/semua.parquet")
h["bulan"] = h["tanggal"].dt.to_period("M")
hb = h.groupby(["titik", "bulan"])["hujan_mm"].sum().unstack(0)
iklim = hb[hb.index <= pd.Period("2018-12", "M")]
rata, sb = iklim.groupby(iklim.index.month).mean(), iklim.groupby(iklim.index.month).std()
zt = (hb - rata.loc[hb.index.month].values) / sb.loc[hb.index.month].values
Z = pd.DataFrame({k: zt[v].mean(axis=1) for k, v in PETA.items()})

# ---- harga & keranjang 30
adj = {}
for k in PETA:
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
adj = adj.reindex(hari)


def hari_ke10(per):
    t = pd.Timestamp(per.year, per.month, 10)
    k = hari.searchsorted(t)
    return hari[k] if k < len(hari) else None


acak = np.random.default_rng(67)
baris = []
for m in Z.index:
    t0, t1 = hari_ke10(m + 1), hari_ke10(m + 2)
    if t0 is None or t1 is None or t1 > BATAS or t0.to_period("M") != m + 1 or t1.to_period("M") != m + 2:
        continue
    rp = pasar[t1] / pasar[t0] - 1
    # info bulan yang sama: kalender m
    awal, akhir = hari[hari.searchsorted(pd.Timestamp(m.start_time))], hari[hari.searchsorted(pd.Timestamp(m.end_time)) - 1]
    for k in PETA:
        a0, a1 = adj.at[t0, k], adj.at[t1, k]
        z = Z.at[m, k]
        if not (np.isfinite(a0) and np.isfinite(a1) and np.isfinite(z)):
            continue
        ab = a1 / a0 - 1 - rp
        if TES:
            ab = (-0.02 * z if TES_TIRUAN else 0.0) + acak.normal(0, 0.10)
        s0, s1 = adj.at[awal, k], adj.at[akhir, k]
        sama = s1 / s0 - 1 - (pasar[akhir] / pasar[awal] - 1) if np.isfinite(s0) and np.isfinite(s1) and not TES else np.nan
        baris.append({"m": m, "kode": k, "z": z, "ab": ab, "sama": sama})
d = pd.DataFrame(baris)
if TES:
    print(f"🧪 MODE TES: abnormal palsu {'-2% x z + derau' if TES_TIRUAN else 'derau saja'}")
print("🔒 Data uji 2019+ DIKUNCI.\n")


def fm(df, kol):
    out = {}
    for m, g in df.groupby("m"):
        if len(g) >= 5 and g["z"].std() > 0 and g[kol].notna().sum() >= 5:
            g = g.dropna(subset=[kol])
            out[m] = np.polyfit(g["z"], g[kol], 1)[0]
    return pd.Series(out)


b = fm(d, "ab")
u2 = d.groupby("m").apply(lambda g: g.loc[g["z"] > 1, "ab"].mean() - g.loc[g["z"] < 0, "ab"].mean()
                          if (g["z"] > 1).any() and (g["z"] < 0).any() else np.nan).dropna()
p = len(b) // 2
print(f"   {len(d)} saham-bulan, {d['kode'].nunique()} saham, {len(b)} bulan FM ({b.index.min()}..{b.index.max()}); median {d.groupby('m').size().median():.0f} saham/bln")
print(f"   U1 FM kemiringan per +1 z : {b.mean():+.3%}  t {t_rata(b):+.2f}  (paruh {t_rata(b.iloc[:p]):+.1f}/{t_rata(b.iloc[p:]):+.1f})")
print(f"   U2 basah (z>1) − kering (z<0): {u2.mean():+.3%}  t {t_rata(u2):+.2f}  ({len(u2)} bln)")
if not TES:
    bs = fm(d.rename(columns={"ab": "x", "sama": "ab"}), "ab")
    bb = fm(d[d["kode"].isin(BATUBARA)], "ab")
    print(f"   info bulan SAMA (mekanisme): {bs.mean():+.3%} t {t_rata(bs):+.2f} | batu bara saja (bulan depan): {bb.mean():+.3%} t {t_rata(bb):+.2f}")
hasil = {"U1": t_rata(b), "U2": t_rata(u2)}
lolos = [k for k, v in hasil.items() if abs(v) > 3]
print(f"\n   KEPUTUSAN #67 (|t| > 3): {'✅ ' + ', '.join(lolos) if lolos else '❌ tidak ada yang lolos'}")

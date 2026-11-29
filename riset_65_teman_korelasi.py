"""
RISET #65: MOMENTUM "TEMAN" DARI JARINGAN KORELASI (Ali-Hirshleifer 2020; Cohen-Frazzini 2008; Anton-Polk 2014) -> saham IDX, data LATIH
Pra-registrasi: docs/prareg_65_teman_korelasi.md (di-commit SEBELUM hubungan teman-return dihitung).
TEMAN = 10 saham semesta dgn korelasi return harian RESIDUAL (250 hari) tertinggi; PEER = rata-rata return bulan ini teman.
U1 IC(PEER, r) | U2 Fama-MacBeth PEER + r0 + S1 | U3 beli 20% teratas bersih biaya B - semesta (t > +3). Kerangka #13.
Uji kode: --tes-tiruan (+0,5 x PEER) / --tes-kosong / --potong-data (IDENTIK). Data uji 2019+ DIKUNCI.
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(".").resolve()))
from biaya_idx import tabel_tick_historis

TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
POTONG = "--potong-data" in sys.argv
BATAS = pd.Timestamp("2018-12-31")
JENDELA, MIN_HARI, K = 250, 200, 10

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


def nilai_t(s):
    s = pd.Series(s).dropna()
    return s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else np.nan


kode13 = Path("riset_13_s2_hemat.py").read_text(encoding="utf-8").split("def simulasi(varian):")[0]
g = {"__file__": "riset_13_s2_hemat.py"}
simpan, sys.argv = sys.argv, [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(kode13, "riset_13_bagian", "exec"), g)
sys.argv = simpan
gg = g["g"]
akhir_bulan, lolos, ret_pegang, sinyal = g["akhir_bulan"], g["lolos"], g["ret_pegang"].copy(), g["sinyal"]
adj, harga_akhir = gg["adj"], gg["harga_akhir"]
tgl_jual = pd.Series(gg["awal_bulan"]).shift(-2).reset_index(drop=True)
if POTONG:
    print(f"   (cek potong: harga terakhir {adj.index.max():%Y-%m-%d})")
tick = tabel_tick_historis(gg["tutup"], pd.read_parquet("data/raw/aksi_idx/semua.parquet"))
biaya_rt = (0.004 + 1.2 * tick.loc[akhir_bulan]).reset_index(drop=True)
r0 = harga_akhir / harga_akhir.shift(1) - 1
r0.index = ret_pegang.index
S1 = sinyal["S1"]
r_harian = adj.pct_change(fill_method=None)
pos = {t: k for k, t in enumerate(adj.index)}
info = pd.read_parquet("data/raw/fundamental_idx/info/2026-11-21.parquet")
sektor = info.assign(kode=info["kode"].str.replace(".JK", "", regex=False)).set_index("kode")["sector"]


def teman_bulan(i):
    """-> {saham: [teman]} memakai return harian s/d akhir bulan i saja, + statistik."""
    ok = lolos.loc[i]
    kode = ok.index[ok]
    k_akhir = pos[pd.Timestamp(akhir_bulan[i])]
    w = r_harian.iloc[max(0, k_akhir - JENDELA + 1):k_akhir + 1][kode]
    res = w.sub(w.mean(axis=1), axis=0)
    m = res.corr(min_periods=MIN_HARI).to_numpy(copy=True)        # pandas 3: .values read-only
    np.fill_diagonal(m, np.nan)
    c = pd.DataFrame(m, index=kode, columns=kode)
    hasil, kor = {}, []
    for s in c.columns:
        x = c[s].dropna()
        x = x[x > 0].sort_values(ascending=False).head(K)
        if len(x) >= 3:
            hasil[s] = list(x.index)
            kor.append(x.mean())
    return hasil, (np.mean(kor) if kor else np.nan)


TEMAN, KOR = {}, {}
for i, t in enumerate(akhir_bulan):
    if i == 0 or pd.isna(tgl_jual.iloc[i]) or tgl_jual.iloc[i] > BATAS:
        continue
    TEMAN[i], KOR[i] = teman_bulan(i)
PEER = pd.DataFrame(np.nan, index=ret_pegang.index, columns=ret_pegang.columns)
for i, tm in TEMAN.items():
    for s, f in tm.items():
        PEER.loc[i, s] = r0.loc[i, f].mean()

if TES_TIRUAN or TES_KOSONG:
    acak = np.random.default_rng(65)
    palsu = pd.DataFrame(acak.normal(0.01, 0.10, ret_pegang.shape), index=ret_pegang.index, columns=ret_pegang.columns)
    if TES_TIRUAN:
        palsu = palsu + 0.5 * PEER.fillna(0)
    ret_pegang = palsu.where(ret_pegang.notna())
    print(f"🧪 MODE TES: return bulan depan PALSU {'+ 0,5 x PEER' if TES_TIRUAN else 'tanpa pola'}")

baris, w_lama = [], pd.Series(dtype=float)
for i in TEMAN:
    ok = lolos.loc[i] & ret_pegang.loc[i].notna() & PEER.loc[i].notna() & r0.loc[i].notna() & S1.loc[i].notna()
    if ok.sum() < gg["MIN_SAHAM"]:
        continue
    pe, rr, own, s1 = PEER.loc[i][ok], ret_pegang.loc[i][ok], r0.loc[i][ok], S1.loc[i][ok]
    rk = lambda x: x.rank(pct=True) - 0.5
    X = np.column_stack([np.ones(len(pe)), rk(pe), rk(own), rk(s1)])
    b = np.linalg.lstsq(X, rk(rr).values, rcond=None)[0]
    pilih = sorted(pe.index[pe.rank(pct=True) > 0.8])
    w = pd.Series(1 / len(pilih), index=pilih)
    semua = w.index.union(w_lama.index)
    dw = (w.reindex(semua, fill_value=0) - w_lama.reindex(semua, fill_value=0)).abs()
    biaya = (dw * biaya_rt.loc[i].reindex(semua).fillna(0.012) / 2).sum()
    se = [np.mean([sektor.get(f) == sektor.get(s) for f in TEMAN[i][s]]) for s in pe.index if pd.notna(sektor.get(s))]
    baris.append({"t": akhir_bulan[i], "n": int(ok.sum()), "ic": pe.rank().corr(rr.rank()), "b_pe": b[1], "b_own": b[2], "b_s1": b[3],
                  "bersih": rr[pilih].mean() - biaya - rr.mean(), "biaya": biaya, "kor": KOR[i], "sesektor": np.mean(se) if se else np.nan})
    w_lama = w
d = pd.DataFrame(baris).set_index("t")
print("🔒 Data uji (2019+) DIKUNCI.\n")
p = len(d) // 2
print(f"   {len(d)} bulan ({d.index.min():%Y-%m} s/d {d.index.max():%Y-%m}), semesta median {d['n'].median():.0f}; korelasi residual rata-rata "
      f"dgn teman {d['kor'].mean():+.2f}; porsi teman se-sektor {d['sesektor'].mean():.0%} (acak ~{1 / sektor.nunique():.0%})")
print(f"   U1 IC(PEER, r)                  : {d['ic'].mean():+.4f}  t {nilai_t(d['ic']):+.2f}  (paruh {nilai_t(d['ic'].iloc[:p]):+.1f}/{nilai_t(d['ic'].iloc[p:]):+.1f})")
print(f"   U2 Fama-MacBeth PEER | r0, S1   : {d['b_pe'].mean():+.4f}  t {nilai_t(d['b_pe']):+.2f}  | info r0 t {nilai_t(d['b_own']):+.2f}, S1 t {nilai_t(d['b_s1']):+.2f}")
print(f"   U3 20% teratas BERSIH − semesta : {d['bersih'].mean():+.3%}/bln  t {nilai_t(d['bersih']):+.2f}  (biaya {d['biaya'].mean():.3%})")
hasil = {"U1": nilai_t(d["ic"]), "U2": nilai_t(d["b_pe"]), "U3": nilai_t(d["bersih"])}
lolos_ = [k for k, v in hasil.items() if (abs(v) > 3 if k != "U3" else v > 3)]
print(f"\n   KEPUTUSAN #65: {'✅ ' + ', '.join(lolos_) if lolos_ else '❌ tidak ada yang lolos'}")

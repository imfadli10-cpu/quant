"""
RISET #70: ILUSI HARGA NOMINAL (Birru-Wang 2016 JFE) -> saham IDX bulan depan, data LATIH
Pra-registrasi: docs/prareg_70_harga_nominal.md (di-commit SEBELUM hubungan harga-return dilihat).
P = log harga TRANSAKSI ASLI (Close Yahoo dibalik split; biaya_idx.harga_asli). U1 IC(P, r) | U2 FM P + S1 + S2 + log median nilai |
U3 semesta tanpa 20% termurah, bersih biaya B - semesta (t > +3). Kerangka #13.
Uji kode: --tes-tiruan (+1% x z(P)) / --tes-kosong / --potong-data (IDENTIK; raw/aksi_idx TIDAK dipotong — lihat pra-registrasi).
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(".").resolve()))
from biaya_idx import harga_asli, tabel_tick_historis

TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
POTONG = "--potong-data" in sys.argv
BATAS = pd.Timestamp("2018-12-31")

if POTONG:
    _baca = pd.read_parquet

    def _terpotong(*a, **k):
        d = _baca(*a, **k)
        if a and "aksi_idx" in str(a[0]):
            return d                                  # metadata split utk mengembalikan harga transaksi asli (bukan info return)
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
tutup = gg["tutup"]
tgl_jual = pd.Series(gg["awal_bulan"]).shift(-2).reset_index(drop=True)
aksi = pd.read_parquet("data/raw/aksi_idx/semua.parquet")
aksi["tanggal"] = pd.to_datetime(aksi["tanggal"]).astype("datetime64[ns]")
tick = tabel_tick_historis(tutup, aksi)
biaya_rt = (0.004 + 1.2 * tick.loc[akhir_bulan]).reset_index(drop=True)
ak = pd.DatetimeIndex(akhir_bulan)
tutup_ak = tutup.reindex(ak)
asli = pd.DataFrame({k: harga_asli(tutup_ak[k], aksi, k) for k in tutup_ak.columns})
P = np.log(asli.where(asli > 0)).reset_index(drop=True)
P.index = ret_pegang.index
LIK = np.log(gg["median_nilai"].reindex(ak, method="ffill")).reset_index(drop=True)
LIK.index = ret_pegang.index
S1, S2 = sinyal["S1"], sinyal["S2"]

if TES_TIRUAN or TES_KOSONG:
    acak = np.random.default_rng(70)
    palsu = pd.DataFrame(acak.normal(0.01, 0.10, ret_pegang.shape), index=ret_pegang.index, columns=ret_pegang.columns)
    if TES_TIRUAN:
        for i in range(len(palsu)):
            x = P.loc[i][lolos.loc[i]].dropna()
            if len(x) > 10:
                palsu.loc[i, x.index] += 0.01 * (x - x.mean()) / x.std()
    ret_pegang = palsu.where(ret_pegang.notna())
    print(f"🧪 MODE TES: return bulan depan PALSU {'+ 1% x z(P)' if TES_TIRUAN else 'tanpa pola'}")

baris, w_lama = [], pd.Series(dtype=float)
for i, t in enumerate(akhir_bulan):
    if pd.isna(tgl_jual.iloc[i]) or tgl_jual.iloc[i] > BATAS:
        continue
    ok = lolos.loc[i] & ret_pegang.loc[i].notna() & P.loc[i].notna() & S1.loc[i].notna() & S2.loc[i].notna() & LIK.loc[i].notna()
    if ok.sum() < gg["MIN_SAHAM"]:
        continue
    p, rr = P.loc[i][ok], ret_pegang.loc[i][ok]
    rk = lambda x: x.rank(pct=True) - 0.5
    X = np.column_stack([np.ones(len(p)), rk(p), rk(S1.loc[i][ok]), rk(S2.loc[i][ok]), rk(LIK.loc[i][ok])])
    b = np.linalg.lstsq(X, rk(rr).values, rcond=None)[0]
    pilih = sorted(p.index[p.rank(pct=True) > 0.2])
    w = pd.Series(1 / len(pilih), index=pilih)
    semua = w.index.union(w_lama.index)
    dw = (w.reindex(semua, fill_value=0) - w_lama.reindex(semua, fill_value=0)).abs()
    biaya = (dw * biaya_rt.loc[i].reindex(semua).fillna(0.012) / 2).sum()
    q = pd.qcut(p.rank(method="first"), 5, labels=False)
    baris.append({"t": t, "n": int(ok.sum()), "ic": p.rank().corr(rr.rank()), "b_p": b[1], "kor_lik": p.rank().corr(LIK.loc[i][ok].rank()),
                  "bersih": rr[pilih].mean() - biaya - rr.mean(), "biaya": biaya, **{f"K{k + 1}": rr[q == k].mean() for k in range(5)},
                  "harga_median": float(np.exp(p.median()))})
    w_lama = w
d = pd.DataFrame(baris).set_index("t")
print("🔒 Data uji (2019+) DIKUNCI.\n")
h = len(d) // 2
print(f"   {len(d)} bulan ({d.index.min():%Y-%m} s/d {d.index.max():%Y-%m}), semesta median {d['n'].median():.0f}; harga asli median Rp{d['harga_median'].median():,.0f}; "
      f"korelasi peringkat P–likuiditas {d['kor_lik'].mean():+.2f}")
print(f"   U1 IC(P, r)                     : {d['ic'].mean():+.4f}  t {nilai_t(d['ic']):+.2f}  (paruh {nilai_t(d['ic'].iloc[:h]):+.1f}/{nilai_t(d['ic'].iloc[h:]):+.1f})")
print(f"   U2 FM P | S1, S2, likuiditas    : {d['b_p'].mean():+.4f}  t {nilai_t(d['b_p']):+.2f}")
print(f"   U3 tanpa 20% termurah − semesta : {d['bersih'].mean():+.3%}/bln  t {nilai_t(d['bersih']):+.2f}  (biaya {d['biaya'].mean():.3%})")
print("   info kuintil harga (K1 termurah) rata return/bln: " + " | ".join(f"K{k} {d[f'K{k}'].mean():+.2%}" for k in range(1, 6)))
hasil = {"U1": nilai_t(d["ic"]), "U2": nilai_t(d["b_p"]), "U3": nilai_t(d["bersih"])}
lolos_ = [k for k, v in hasil.items() if (abs(v) > 3 if k != "U3" else v > 3)]
print(f"\n   KEPUTUSAN #70: {'✅ ' + ', '.join(lolos_) if lolos_ else '❌ tidak ada yang lolos'}")

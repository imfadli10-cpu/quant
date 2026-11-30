"""
RISET #71: S2 dengan SARINGAN HARGA NOMINAL (buang 40% termurah, harga transaksi asli) vs S2 asli — data LATIH saja
Pra-registrasi: docs/prareg_71_s2_saring_harga.md. Keputusan: t(D) > +2 & rata D > 0 -> paper eksperimen 's2h' (tanpa uang).
D = S2H bersih - S2 bersih (biaya B), jumlah saham sama. Kerangka #13. S2 resmi TIDAK diubah.
Uji kode: --tes-tiruan (40% termurah -2%/bln) / --tes-kosong / --potong-data (IDENTIK; aksi_idx tidak dipotong).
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
            return d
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
asli = pd.DataFrame({k: harga_asli(tutup_ak[k], aksi, k) for k in tutup_ak.columns}).reset_index(drop=True)
asli.index = ret_pegang.index
S2 = sinyal["S2"]

if TES_TIRUAN or TES_KOSONG:
    acak = np.random.default_rng(71)
    palsu = pd.DataFrame(acak.normal(0.01, 0.10, ret_pegang.shape), index=ret_pegang.index, columns=ret_pegang.columns)
    if TES_TIRUAN:
        for i in range(len(palsu)):
            x = asli.loc[i][lolos.loc[i]].dropna()
            if len(x) > 10:
                palsu.loc[i, x.index[x.rank(pct=True) <= 0.4]] -= 0.02
    ret_pegang = palsu.where(ret_pegang.notna())
    print(f"🧪 MODE TES: return PALSU {'40% termurah -2%/bln' if TES_TIRUAN else 'tanpa pola'}")


def biaya_dari(w, w_lama, i):
    semua = w.index.union(w_lama.index)
    dw = (w.reindex(semua, fill_value=0) - w_lama.reindex(semua, fill_value=0)).abs()
    return (dw * biaya_rt.loc[i].reindex(semua).fillna(0.012) / 2).sum(), dw.sum() / 2


baris, wl = [], {"A": pd.Series(dtype=float), "H": pd.Series(dtype=float)}
for i, t in enumerate(akhir_bulan):
    if pd.isna(tgl_jual.iloc[i]) or tgl_jual.iloc[i] > BATAS:
        continue
    ok = lolos.loc[i] & ret_pegang.loc[i].notna() & asli.loc[i].notna()
    for k in sinyal:                                   # PERSIS S2 resmi (#13 V0): keempat sinyal sah
        ok &= sinyal[k].loc[i].notna()
    if ok.sum() < gg["MIN_SAHAM"]:
        continue
    s2, rr, hp = S2.loc[i][ok], ret_pegang.loc[i][ok], asli.loc[i][ok]
    pa = sorted(s2.index[pd.qcut(s2.rank(method="first"), 5, labels=False) == 4])     # = S2 resmi (nilai kembar: urutan kemunculan)
    n = len(pa)
    s2h = s2[hp.rank(pct=True) > 0.4]
    ph = sorted(s2h.index[s2h.rank(method="first", ascending=False) <= n])
    h = {"t": t, "n": n, "U": rr.mean(), "overlap": len(set(pa) & set(ph)) / n}
    for k, pilih in (("A", pa), ("H", ph)):
        w = pd.Series(1 / len(pilih), index=pilih)
        b, putar = biaya_dari(w, wl[k], i)
        h[f"{k}_bersih"], h[f"{k}_putar"], h[f"{k}_biaya"] = rr[pilih].mean() - b, putar, b
        wl[k] = w
    baris.append(h)
d = pd.DataFrame(baris).set_index("t")
d["D"] = d["H_bersih"] - d["A_bersih"]
print("🔒 Data uji (2019+) DIKUNCI.\n")
p = len(d) // 2
print(f"   {len(d)} bulan ({d.index.min():%Y-%m} s/d {d.index.max():%Y-%m}); median {d['n'].median():.0f} saham; overlap pilihan S2 vs S2H {d['overlap'].mean():.0%}")
print(f"   S2 asli : bersih − semesta {(d['A_bersih'] - d['U']).mean():+.3%}/bln t {nilai_t(d['A_bersih'] - d['U']):+.2f} (putar {d['A_putar'].mean():.0%}, biaya {d['A_biaya'].mean():.2%})")
print(f"   S2H     : bersih − semesta {(d['H_bersih'] - d['U']).mean():+.3%}/bln t {nilai_t(d['H_bersih'] - d['U']):+.2f} (putar {d['H_putar'].mean():.0%}, biaya {d['H_biaya'].mean():.2%})")
print(f"   D = S2H − S2 (bersih): {d['D'].mean():+.3%}/bln  t {nilai_t(d['D']):+.2f}  (paruh {nilai_t(d['D'].iloc[:p]):+.1f}/{nilai_t(d['D'].iloc[p:]):+.1f})")
ok_ = nilai_t(d["D"]) > 2 and d["D"].mean() > 0
print(f"\n   KEPUTUSAN #71 (t(D) > +2 & rata > 0): {'✅ S2H -> paper EKSPERIMEN s2h' if ok_ else '❌ tidak dipakai'}")

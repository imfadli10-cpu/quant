"""
RISET #72: MODEL MARKOV TERSEMBUNYI (HMM) rezim IHSG -> S2 − semesta bulan depan — data LATIH saja
Pra-registrasi: docs/prareg_72_hmm_rezim.md (commit 2c641d4, SEBELUM data asli).
HMM Gaussian 2 keadaan pada log return harian IHSG, dilatih ulang tiap akhir bulan (jendela berkembang, min 1.500 hari, 10 inisialisasi);
p(t) = probabilitas TERSARING keadaan turbulen (varians lebih besar) di hari terakhir <= t.
U1 (PENENTU): OLS D(t+1) = a + b p(t), White HC0; LOLOS bila t(b) < -3. D = S2 kotor − semesta (kerangka #13 V0 / #71).
Uji kode: --tes-tiruan (IHSG & D palsu dari HMM diketahui) / --tes-kosong / --potong-data (IDENTIK).
"""
import contextlib
import io
import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM

sys.path.insert(0, str(Path(".").resolve()))
from biaya_idx import tabel_tick_historis

logging.getLogger("hmmlearn").setLevel(logging.CRITICAL)
warnings.filterwarnings("ignore")
TES_TIRUAN, TES_KOSONG = "--tes-tiruan" in sys.argv, "--tes-kosong" in sys.argv
POTONG = "--potong-data" in sys.argv
BATAS = pd.Timestamp("2018-12-31")
MIN_HARI, N_INIT = 1500, 10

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


def ols_white(y, x):
    """y = a + X b; kembalikan (koef, t White HC0). x boleh 1 atau beberapa kolom."""
    y, x = np.asarray(y, float), np.asarray(x, float).reshape(len(y), -1)
    X = np.column_stack([np.ones(len(y)), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    XtX = np.linalg.inv(X.T @ X)
    V = XtX @ (X.T * e ** 2) @ X @ XtX
    return b, b / np.sqrt(np.diag(V))


def nilai_t(s):
    s = pd.Series(s).dropna()
    return s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else np.nan


# ---------- kerangka S2 (#13 V0, sama #71) ----------
kode13 = Path("riset_13_s2_hemat.py").read_text(encoding="utf-8").split("def simulasi(varian):")[0]
g = {"__file__": "riset_13_s2_hemat.py"}
simpan, sys.argv = sys.argv, [sys.argv[0]]
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(kode13, "riset_13_bagian", "exec"), g)
sys.argv = simpan
gg = g["g"]
akhir_bulan, lolos, ret_pegang, sinyal = g["akhir_bulan"], g["lolos"], g["ret_pegang"].copy(), g["sinyal"]
awal_bulan = pd.DatetimeIndex(gg["awal_bulan"])
tgl_jual = pd.Series(awal_bulan).shift(-2).reset_index(drop=True)
tick = tabel_tick_historis(gg["tutup"], pd.read_parquet("data/raw/aksi_idx/semua.parquet"))
biaya_rt = (0.004 + 1.2 * tick.loc[akhir_bulan]).reset_index(drop=True)

ihsg = pd.read_parquet("data/raw/harga/IHSG.parquet")["Close"]
ihsg.index = pd.to_datetime(ihsg.index).tz_localize(None).normalize().astype("datetime64[ns]")
r = np.log(ihsg).diff().dropna()
if POTONG:
    print(f"   (cek potong: IHSG terakhir {r.index.max():%Y-%m-%d})")

benar = None
if TES_TIRUAN or TES_KOSONG:
    acak = np.random.default_rng(72)
    P = np.array([[0.99, 0.01], [0.03, 0.97]])
    mu, sb = np.array([0.0008, -0.0010]), np.array([0.010, 0.025])
    s = np.zeros(len(r), int)
    for k in range(1, len(r)):
        s[k] = acak.choice(2, p=P[s[k - 1]])
    r = pd.Series(mu[s] + sb[s] * acak.standard_normal(len(r)), index=r.index)
    benar = pd.Series(s, index=r.index)
    print(f"🧪 MODE TES: IHSG PALSU dari HMM 2 keadaan (porsi turbulen {s.mean():.0%}); D = "
          f"{'−3% × porsi hari turbulen bulan t+1 + derau 3,5%' if TES_TIRUAN else 'derau 3,5% saja'}")


def p_turbulen(t):
    x = r[r.index <= t].values.reshape(-1, 1)
    if len(x) < MIN_HARI:
        return np.nan, np.nan
    terbaik, skor = None, -np.inf
    for benih in range(N_INIT):
        m = GaussianHMM(n_components=2, covariance_type="full", n_iter=200, random_state=benih)
        try:
            m.fit(x)
            sc = m.score(x)
        except Exception:
            continue
        if np.isfinite(sc) and sc > skor:
            terbaik, skor = m, sc
    var = terbaik.covars_.reshape(2)
    turb = int(np.argmax(var))
    post = terbaik.predict_proba(x)[-1, turb]           # baris terakhir posterior = probabilitas TERSARING (forward)
    return post, np.sqrt(var[turb] / var[1 - turb])


# ---------- per bulan ----------
baris, w_lama = [], {"S": pd.Series(dtype=float), "H": pd.Series(dtype=float)}
for i, t in enumerate(akhir_bulan):
    if pd.isna(tgl_jual.iloc[i]) or tgl_jual.iloc[i] > BATAS:
        continue
    ok = lolos.loc[i] & ret_pegang.loc[i].notna()
    for k in sinyal:                                   # PERSIS S2 resmi (#13 V0): keempat sinyal sah
        ok &= sinyal[k].loc[i].notna()
    if ok.sum() < gg["MIN_SAHAM"]:
        continue
    s2, rr = sinyal["S2"].loc[i][ok], ret_pegang.loc[i][ok]
    pa = sorted(s2.index[pd.qcut(s2.rank(method="first"), 5, labels=False) == 4])
    semesta = sorted(ok.index[ok])
    p, rasio_sb = p_turbulen(t)
    lalu = r[r.index <= t]
    h = {"t": t, "p": p, "rasio_sb": rasio_sb, "U": rr.mean(), "D": rr[pa].mean() - rr.mean(),
         "rv63": lalu.iloc[-63:].std() * np.sqrt(250),
         "bear24": float(np.exp(lalu.iloc[-500:].sum()) - 1 < 0) if len(lalu) >= 500 else np.nan}
    if benar is not None:
        jendela = (r.index > awal_bulan[i + 1]) & (r.index <= tgl_jual.iloc[i])
        h["frac_turb_depan"] = benar[jendela].mean()
        h["state_benar_t"] = benar[r.index <= t].iloc[-1]
    # U3: S2 kalau p < 0,5, semesta kalau p >= 0,5 (biaya B) vs S2 selalu
    for k, pilih in (("S", pa), ("H", pa if (np.isnan(p) or p < 0.5) else semesta)):
        w = pd.Series(1 / len(pilih), index=pilih)
        semua = w.index.union(w_lama[k].index)
        dw = (w.reindex(semua, fill_value=0) - w_lama[k].reindex(semua, fill_value=0)).abs()
        h[f"{k}_bersih"] = (w * rr[pilih]).sum() - (dw * biaya_rt.loc[i].reindex(semua).fillna(0.012) / 2).sum()
        w_lama[k] = w
    baris.append(h)
    if len(baris) % 25 == 0:
        print(f"   ... {t:%Y-%m} ({len(baris)} bulan)", flush=True)

d = pd.DataFrame(baris).set_index("t")
if TES_TIRUAN or TES_KOSONG:
    derau = np.random.default_rng(7272).normal(0, 0.035, len(d))
    efek = float(__import__("os").environ.get("EFEK", "0.03"))
    d["D"] = (-efek * d["frac_turb_depan"] if TES_TIRUAN else 0) + derau
    st = d.dropna(subset=["p"])
    print(f"   ketepatan keadaan tersaring (p>=0,5 vs keadaan benar hari t): {((st['p'] >= 0.5) == (st['state_benar_t'] == 1)).mean():.0%}")
d = d.dropna(subset=["p"])
print("🔒 Data uji (2019+) DIKUNCI.\n")
print(f"   {len(d)} bulan ({d.index.min():%Y-%m} s/d {d.index.max():%Y-%m}); p >= 0,5 di {(d['p'] >= 0.5).mean():.0%} bulan; "
      f"sb turbulen/tenang median {d['rasio_sb'].median():.2f}x")
print("   bulan turbulen per tahun: " + ", ".join(f"{y}:{n}" for y, n in (d['p'] >= 0.5).groupby(d.index.year).sum().astype(int).items()))
b, tt = ols_white(d["D"], d["p"])
p2 = len(d) // 2
b1, t1 = ols_white(d["D"].iloc[:p2], d["p"].iloc[:p2])
b2, t2 = ols_white(d["D"].iloc[p2:], d["p"].iloc[p2:])
print(f"\n   U1 (PENENTU) D(t+1) = a + b·p(t): b {b[1]:+.3%} per p=1  t {tt[1]:+.2f}  (paruh {t1[1]:+.1f}/{t2[1]:+.1f}); "
      f"D rata {d['D'].mean():+.3%}/bln")
print(f"       D saat p>=0,5: {d.loc[d['p'] >= 0.5, 'D'].mean():+.3%}/bln  vs p<0,5: {d.loc[d['p'] < 0.5, 'D'].mean():+.3%}/bln")
bu, tu = ols_white(d["U"], d["p"])
print(f"   U2 (info) semesta U(t+1) = a + b·p(t): b {bu[1]:+.3%}  t {tu[1]:+.2f}")
dif = d["H_bersih"] - d["S_bersih"]
print(f"   U3 (info) strategi HMM − S2 (bersih biaya B): {dif.mean():+.3%}/bln  t {nilai_t(dif):+.2f}")
z = (d["rv63"] - d["rv63"].mean()) / d["rv63"].std()
bv, tv = ols_white(d["D"], z)
bg, tg = ols_white(d["D"], np.column_stack([d["p"], z]))
print(f"   info: D ~ z vol 63 hari: t {tv[1]:+.2f} | D ~ p + z vol: t(p) {tg[1]:+.2f}, t(vol) {tg[2]:+.2f} | "
      f"kor(p, vol63) {d['p'].corr(d['rv63']):+.2f}, kor(p, bear24 #40) {d['p'].corr(d['bear24']):+.2f}")
print("   6 bulan D terburuk: " + ", ".join(f"{i:%Y-%m} {v:+.1%} (p {d.loc[i, 'p']:.2f})" for i, v in d["D"].nsmallest(6).items()))
lolos_ = tt[1] < -3
print(f"\n   KEPUTUSAN #72 (t(b) < −3): {'✅ paper EKSPERIMEN s2hmm' if lolos_ else '❌ belum terbukti dgn desain ini'}")
if not (TES_TIRUAN or TES_KOSONG):
    Path("data/olah").mkdir(parents=True, exist_ok=True)
    d.to_parquet("data/olah/riset72_latih" + ("_potong" if POTONG else "") + ".parquet")

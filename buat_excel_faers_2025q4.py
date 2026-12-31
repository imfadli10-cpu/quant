"""Buat file Excel data tugas: FDA Adverse Event Reporting System (FAERS) - Q4 2025.
Sumber resmi FDA: https://fis.fda.gov/content/Exports/faers_ascii_2025q4.zip
1 baris = 1 laporan (primaryid). Tabel DEMO + ringkasan DRUG, INDI, REAC, RPSR, OUTC dari rilis yang SAMA (bukan gabungan antar tahun).
Nilai kosong DIBIARKAN kosong (bahan imputasi). Tidak ada angka yang diubah/dihitung ulang selain hitungan jumlah obat/reaksi & bendera outcome.
Jalankan: python buat_excel_faers_2025q4.py <folder ASCII>"""
import sys
from pathlib import Path

import pandas as pd

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "data/faers/x/ASCII")
OUT = Path.home() / "Downloads" / "TUGAS MANDIRI - FAERS Q4 2025"
OUT.mkdir(parents=True, exist_ok=True)
F = OUT / "FAERS_Q4_2025_Adverse_Event_Reports.xlsx"
baca = lambda t: pd.read_csv(SRC / f"{t}25Q4.txt", sep="$", dtype=str, encoding="latin1")

demo = baca("DEMO")
drug = baca("DRUG")
indi = baca("INDI")
reac = baca("REAC")
rpsr = baca("RPSR")
outc = baca("OUTC")
assert demo.primaryid.is_unique

# --- obat: jumlah obat, jumlah obat tersangka, dan obat tersangka utama (role PS) ---
drug["role_cod"] = drug.role_cod.str.strip()
g = drug.groupby("primaryid")
agg_drug = pd.DataFrame({"n_drugs": g.size(), "n_suspect_drugs": g.role_cod.apply(lambda s: s.isin(["PS", "SS"]).sum())})
ps = drug[drug.role_cod == "PS"].sort_values(["primaryid", "drug_seq"]).drop_duplicates("primaryid")
ps = ps.set_index("primaryid")[["drug_seq", "drugname", "prod_ai", "route", "dose_form"]].rename(columns={
    "drugname": "ps_drugname", "prod_ai": "ps_active_ingredient", "route": "ps_route", "dose_form": "ps_dose_form"})
ind = indi.rename(columns={"indi_drug_seq": "drug_seq"}).drop_duplicates(["primaryid", "drug_seq"])
ps = ps.reset_index().merge(ind[["primaryid", "drug_seq", "indi_pt"]], on=["primaryid", "drug_seq"], how="left")
ps = ps.rename(columns={"indi_pt": "ps_indication"}).drop(columns="drug_seq").set_index("primaryid")

# --- reaksi ---
gr = reac.groupby("primaryid")
agg_reac = pd.DataFrame({"n_reactions": gr.size(), "first_reaction_pt": gr.pt.first()})

# --- sumber laporan & outcome ---
src = rpsr.groupby("primaryid").rpsr_cod.apply(lambda s: ";".join(sorted(set(s.dropna().str.strip())))).rename("report_source")
outc["outc_cod"] = outc.outc_cod.str.strip()
flag = pd.crosstab(outc.primaryid, outc.outc_cod).clip(upper=1)
NAMA_OUT = {"DE": "outcome_death", "HO": "outcome_hospitalization", "LT": "outcome_life_threatening", "DS": "outcome_disability",
            "CA": "outcome_congenital_anomaly", "RI": "outcome_required_intervention", "OT": "outcome_other_serious"}
flag = flag.reindex(columns=list(NAMA_OUT), fill_value=0).rename(columns=NAMA_OUT)

KEEP = ["primaryid", "caseid", "caseversion", "i_f_code", "event_dt", "fda_dt", "rept_cod", "age", "age_cod", "age_grp", "sex",
        "wt", "wt_cod", "occp_cod", "reporter_country", "occr_country"]
d = demo[KEEP].set_index("primaryid")
d = d.join(agg_drug).join(ps).join(agg_reac).join(src).join(flag)
for c in NAMA_OUT.values():
    d[c] = d[c].fillna(0).astype(int)                      # laporan tanpa baris OUTC = tidak ada outcome serius
d = d.rename(columns={"outcome_death": "DIED"}).reset_index()
cols = [c for c in d.columns if c != "DIED"] + ["DIED"]
d = d[cols]
for c in ["age", "wt"]:
    d[c] = pd.to_numeric(d[c], errors="coerce")
for c in ["n_drugs", "n_suspect_drugs", "n_reactions"]:
    d[c] = pd.to_numeric(d[c], errors="coerce")
assert len(d) == 385288

KET = {
    "primaryid": "ID unik laporan (FDA)", "caseid": "ID kasus", "caseversion": "Versi kasus",
    "i_f_code": "I = laporan awal, F = laporan lanjutan (follow-up)", "event_dt": "Tanggal kejadian efek samping (YYYYMMDD, bisa parsial)",
    "fda_dt": "Tanggal FDA menerima laporan (YYYYMMDD)", "rept_cod": "Jenis laporan: EXP = expedited (serius), PER = periodik, DIR = langsung ke FDA",
    "age": "Umur pasien (angka; satuannya di age_cod)", "age_cod": "Satuan umur: YR = tahun, MON = bulan, WK = minggu, DY = hari, HR = jam, DEC = dekade",
    "age_grp": "Kelompok umur: N = neonatus, I = bayi, C = anak, T = remaja, A = dewasa, E = lansia", "sex": "Jenis kelamin: F = perempuan, M = laki-laki",
    "wt": "Berat badan (angka; satuannya di wt_cod)", "wt_cod": "Satuan berat: KG atau LBS",
    "occp_cod": "Profesi pelapor: MD = dokter, PH = apoteker, HP = tenaga kesehatan lain, LW = pengacara, CN = konsumen",
    "reporter_country": "Negara pelapor", "occr_country": "Negara tempat kejadian",
    "n_drugs": "Jumlah obat yang tercantum di laporan", "n_suspect_drugs": "Jumlah obat yang dicurigai (PS + SS)",
    "ps_drugname": "Nama obat tersangka utama (primary suspect)", "ps_active_ingredient": "Bahan aktif obat tersangka utama",
    "ps_route": "Cara pemberian obat tersangka utama (oral, intravena, dll.)", "ps_dose_form": "Bentuk sediaan obat tersangka utama",
    "ps_indication": "Indikasi (alasan pemakaian) obat tersangka utama (istilah MedDRA)", "n_reactions": "Jumlah reaksi/efek samping yang dilaporkan",
    "first_reaction_pt": "Reaksi pertama yang dilaporkan (istilah MedDRA)", "report_source": "Sumber laporan (FGN = luar negeri, LIT = literatur, CSM = konsumen, HP = tenaga kesehatan, dll.)",
    "outcome_hospitalization": "Outcome: dirawat inap (1 = ya)", "outcome_life_threatening": "Outcome: mengancam nyawa (1 = ya)",
    "outcome_disability": "Outcome: cacat (1 = ya)", "outcome_congenital_anomaly": "Outcome: kelainan bawaan (1 = ya)",
    "outcome_required_intervention": "Outcome: perlu intervensi untuk mencegah kerusakan permanen (1 = ya)",
    "outcome_other_serious": "Outcome: kejadian serius lain (1 = ya)",
    "DIED": "VARIABEL TARGET: pasien meninggal (outcome DE) (1 = ya, 0 = tidak)",
}
kamus = pd.DataFrame({"Kolom": list(d.columns), "Keterangan": [KET[c] for c in d.columns],
                      "Jumlah kosong (missing)": [int(d[c].isna().sum()) for c in d.columns],
                      "Persen kosong (%)": [round(d[c].isna().mean() * 100, 2) for c in d.columns]})
n1 = int(d.DIED.sum())
ring = pd.DataFrame({"Keterangan": [
    "Nama dataset: FDA Adverse Event Reporting System (FAERS) - Q4 2025 (laporan diterima FDA Oktober-Desember 2025)",
    "Sumber resmi: U.S. Food and Drug Administration (FDA), FAERS Quarterly Data Extract Files (format ASCII)",
    "Halaman sumber: https://fis.fda.gov/extensions/FPD-QDE-FAERS/FPD-QDE-FAERS.html",
    "File unduhan asli: https://fis.fda.gov/content/Exports/faers_ascii_2025q4.zip",
    f"Jumlah baris: {len(d):,} laporan efek samping obat (1 baris = 1 laporan; caseid unik, tidak ada duplikat)".replace(",", "."),
    f"Jumlah kolom: {d.shape[1]}",
    f"Pasien meninggal (DIED = 1): {n1:,} ({n1 / len(d) * 100:.2f}%) -> kelas tidak seimbang".replace(",", "."),
    f"Tidak meninggal (DIED = 0): {len(d) - n1:,} ({(1 - n1 / len(d)) * 100:.2f}%)".replace(",", "."),
    "Cara penyusunan: tabel DEMO (data pasien & laporan) digabung dengan ringkasan tabel DRUG (obat), INDI (indikasi), REAC (reaksi), "
    "RPSR (sumber laporan), dan OUTC (outcome) dari rilis Q4 2025 yang sama, memakai kunci primaryid.",
    "Nilai kosong DIBIARKAN apa adanya dari sumber (tidak diisi) supaya bisa dipakai untuk latihan imputasi missing values.",
    "Catatan: kolom outcome lain (rawat inap, mengancam nyawa, dll.) dicatat bersamaan dengan kematian -> sebaiknya TIDAK dipakai sebagai prediktor "
    "kematian (kebocoran informasi).",
    "Sitasi: U.S. Food and Drug Administration. FDA Adverse Event Reporting System (FAERS) Quarterly Data Extract Files, 2025 Q4.",
]})
with pd.ExcelWriter(F, engine="xlsxwriter", engine_kwargs={"options": {"strings_to_urls": False, "nan_inf_to_errors": False}}) as w:
    ring.to_excel(w, sheet_name="ringkasan", index=False)
    kamus.to_excel(w, sheet_name="kamus_variabel", index=False)
    d.to_excel(w, sheet_name="data", index=False)
    w.sheets["ringkasan"].set_column(0, 0, 150)
    w.sheets["kamus_variabel"].set_column(0, 0, 30)
    w.sheets["kamus_variabel"].set_column(1, 1, 100)
    w.sheets["kamus_variabel"].set_column(2, 3, 20)
print("OK", F, round(F.stat().st_size / 1e6, 1), "MB", d.shape, "meninggal", n1)
print(kamus[["Kolom", "Persen kosong (%)"]].to_string(index=False))

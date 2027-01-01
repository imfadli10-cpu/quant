"""Ubah tugas_faers_imputasi_smote_tomek.py (sel # %%) menjadi notebook .ipynb lalu jalankan supaya output tersimpan di dalamnya."""
import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

SRC = Path(sys.argv[1])
FOLDER = Path(sys.argv[2])
kode = SRC.read_text(encoding="utf-8")
bagian = re.split(r"\n(?=# %%)", kode)

nb = nbformat.v4.new_notebook()
nb.cells.append(nbformat.v4.new_markdown_cell(
    "# Imputasi Missing Values dan Penanganan Data Tidak Seimbang (SMOTE dan Tomek Links)\n"
    "**Data:** FDA Adverse Event Reporting System (FAERS) Q4 2025"))
for b in bagian:
    baris = b.splitlines()
    if not baris[0].startswith("# %%"):
        continue
    judul = baris[0].replace("# %%", "").strip()
    isi = "\n".join(baris[1:]).strip("\n")
    nb.cells.append(nbformat.v4.new_markdown_cell(f"## {judul}"))
    nb.cells.append(nbformat.v4.new_code_cell(isi))

nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(FOLDER)}}).execute()
out = FOLDER / "tugas_faers_imputasi_smote_tomek.ipynb"
nbformat.write(nb, out)
print("OK", out)

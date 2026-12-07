# Download the dataset and create Parquet

[Start here](../README.md) · [Reproduction guide](../docs/REPRODUCING.md)

The survey dataset is **not included in the repository or submission ZIP**.
Download it from the official source, then create the local Parquet with the
supplied script. The demo, synthetic tests and PDF rendering work without it.

## 1. Download the original CSV

The source is the **Joint EVS/WVS 2017-2022 Dataset, ZA7505, version 5.0.0**
(24 June 2024), produced by EVS and WVS and archived by GESIS.

- Open the [official WVS/EVS download page](https://www.worldvaluessurvey.org/WVSEVSjoint2017.jsp).
- Scroll down to the section headed **Data download**.
- In that section, select **CSV: EVS_WVS_Joint_v5.0 CSV**.
- Use the **full Joint EVS/WVS v5.0.0 file**, not a separate EVS-only dataset,
  another wave or an SPSS/Stata/R file. The expected source has 156,658 rows
  and 231 columns.
- If it arrives in an archive, extract the CSV. Rename that CSV to
  **`evs_wvs_dataset.csv`** and put it in **`data/raw/`**.

The final location, relative to the project root, must be:

```text
data/raw/evs_wvs_dataset.csv
```

Keep its original contents: do not open and re-export it through a spreadsheet
application, change delimiters, filter rows or replace missing codes. The filename
also matters because it is recorded in the generated Parquet metadata.

Dataset DOI: [10.4232/1.14320](https://doi.org/10.4232/1.14320).
The optional variable report is listed as **EVS/WVS Joint v5.0 Codebook** under
Documentation on the same page; save it as `docs/ZA7505_cdb.pdf`.

Obtain the files through official access and comply with the producer's usage
terms. This repository does not redistribute the respondent-level survey.
The original CSV is immutable.

## 2. Prepare the environment

From the project root, use Python **3.12.14** and the setup in the main README:

```bash
python3.12 --version
make assure-setup
```

Skip setup if `.venv-assure/` is already prepared. Use the pinned environment
for reproducibility: the frozen Assure checks require matching file hashes.

## 3. Build the EVS Parquet

From the same project root:

```bash
.venv-assure/bin/python scripts/build_evs_parquet.py
```

Expected output includes `Rows: 59,438` and `Columns: 226`. The script creates:

```text
data/processed/evs_v5_0.parquet
data/processed/evs_v5_0.metadata.json
```

It selects `study == 1`, removes the five `_WVS7` columns, checks dimensions and
unique respondent IDs, and records the source checksum. It does not change the
original CSV. `make data` remains available for the original `.venv/` workflow.

## 4. Verify the exact files and continue

For the supplied frozen analyses, run this check from the project root:

```bash
.venv-assure/bin/python - <<'PY'
import json
from pathlib import Path
from evs_assure.protocol import sha256

expected_csv = "bb9094400071c37a0e43fd8b5a21875303d0329f57b51a0ed870fc278659258f"
assert sha256(Path("data/raw/evs_wvs_dataset.csv")) == expected_csv, "Source CSV differs from the project version."
plan = json.loads(Path("03_assure/protocol/part1_plan.json").read_text())
assert sha256(Path(plan["source"]["path"])) == plan["source"]["sha256"], "Parquet differs; check the CSV, filename and pinned environment."
print("Source CSV and Parquet match the supplied project.")
PY
```

If the check fails, verify the release, original CSV contents, filename and
environment. Keep the existing checksum rules. Once it passes, follow the
[reproduction guide](../docs/REPRODUCING.md) for the calculation you want to run.
Creating Parquet prepares the dataset; it does not train a model or create the
private prediction archives required by Assure Part II.

## Data interpretation

The generated files are reproducible local artifacts and remain outside the ZIP.
The builder preserves -1 (don't know), -2 (no answer), -3 (not applicable),
-4 (not asked), -5 (other missing).

Develop uses these codes as missing only in its modelling representation; the
raw data and audit retain their original meanings. Its primary predictor set is
X001, X003, X025R, X028, X047E_EVS5, A009, A165, A173 and cntry_AN; Y is A170.
The local respondent split manifest and out-of-fold probability checkpoints live
in ignored `02_develop/local/`, never in Git or the distributable package.

The audited inferential analysis fits weighted proportions on the training
partition in 30 countries only. Its analysis weights correct the known
country x outcome training retention probabilities. The question is narrowed
from Define's 36-country scope and the reports explicitly state this revision. Predictive training uses 30 countries, with six held out for Assure.

Synthetic example files contain invented profiles only. Neither installed
package tests nor the quickstart needs access to the survey CSV.

# EVS life satisfaction: start here

This university project predicts life satisfaction on a **1-10 scale** from
survey answers about demographics, work, income, health, trust and control.
It also describes population differences and checks the model's reliability.
The final model is histogram gradient boosting. Results describe associations;
they do not establish causal effects.

**New to the project?** Read the reports below, try the example, then follow the
[code guide](docs/CODE_GUIDE.md). You do not need the survey dataset for any of
these steps. No website, hosting or deployment is involved.

## 1. Find the reports

| Course part | What it answers | Read |
|---|---|---|
| Define I-II | What are the data and research questions? | [Original report sources](01_define/report/) (PDFs submitted separately) |
| Develop I | Which models and evaluation rules will we use? | [PDF](02_develop/output/filip_karika_model_development_report_part_1.pdf) |
| Develop II | How were the models trained and compared? | [PDF](02_develop/output/filip_karika_model_development_report_part_2.pdf) |
| Develop III | How can someone install and use the project? | [PDF](02_develop/output/filip_karika_model_development_report_part_3.pdf) |
| Assure I | How well does the frozen model work on held-out people? | [PDF](03_assure/output/filip_karika_model_assurance_report_part_1.pdf) |
| Assure II | Are its probabilities and uncertainty ranges useful? | [PDF](03_assure/output/filip_karika_model_assurance_report_part_2.pdf) |
| Assure III | Where does it stop being trustworthy? | [PDF](03_assure/output/filip_karika_model_assurance_report_part_3.pdf) |

The Develop links open the current, shorter versions: **2 / 2 / 1 pages**.
Earlier versions are kept in `02_develop/output/archived/` in the repository;
the submission ZIP includes only the current Develop PDFs. Rebuilding individual
reports does not update a separately merged full report.

The source contains **59,438 EVS respondents in 36 countries**, surveyed in
2017-2021. The model was trained on **34,740 people in 30 countries**. Six other
countries were held out. Operate is a later course stage.

## 2. Get the project and prepare Python

```bash
git clone https://github.com/sknefi/joint-life-satisfaction-analysis.git
cd joint-life-satisfaction-analysis
```

The repository is private; its owner must grant access. If you were given a
submission ZIP instead, extract it and open a terminal in the folder containing
this README and the Makefile.

Use **Python 3.12.14** for the supplied model and reproducible Assure checks.
The following commands are for macOS/Linux with `make` installed:

```bash
python3.12 --version
make assure-setup
```

The version command should print `Python 3.12.14`. Setup creates a local
`.venv-assure/` environment and installs the pinned dependencies and this package.
Run setup once; the commands below use that environment without activation.
It needs internet access to install dependencies. If you already prepared this
environment for Assure, skip setup. Existing `.venv/` environments remain usable
with the original commands.

## 3. Try a prediction

```bash
make demo
```

Expected message: `Predicted 3 respondents; saved examples/predictions.csv`.
Open that file: the example point scores are **8, 6 and 9**. Each row also has
probabilities for all ten scores and the probability of satisfaction 7-10.
The input [example profiles](examples/respondents.csv) are invented.

To predict your own CSV, keep the same nine input columns:

```bash
.venv-assure/bin/evs-predict --input respondents.csv --output predictions.csv
```

See the [input format](docs/PREDICTION_INPUT.md) for readable field descriptions,
valid codes, supported countries and output columns. The model is already
trained; this command does not train it again.

## 4. Check the project or rebuild the Assure PDFs

```bash
make assure-check
make assure-reports
```

The first command runs the automated tests on synthetic data. The second
rebuilds the three Assure PDFs in `03_assure/output/` using saved results.
**Neither command needs respondent data or retraining.** Rebuilding a PDF is
different from recalculating the analysis that produced its numbers.

## 5. Choose your next step

| I want to... | Go here | Survey data needed? |
|---|---|---|
| Understand the code and know which file to read first | [Code guide](docs/CODE_GUIDE.md) | No |
| Prepare my own input CSV | [Prediction input](docs/PREDICTION_INPUT.md) | No |
| Recalculate training or Assure analyses | [Reproduction guide](docs/REPRODUCING.md) | Yes |
| Understand model selection, weighting and limitations | [Technical notes](docs/TECHNICAL_NOTES.md) | No, to read |
| Read the exact Assure methods and file descriptions | [Assure documentation](03_assure/README.md) | No, to read |
| Find additional commands | `make help` | Depends on the command |

For a first code walkthrough, read:
**`config.py` → `data.py` → `models.py` → `training.py` → `cli.py`**, all inside
`src/evs_model/`. The code guide explains where Assure fits into this flow.

## What is included?

The repository contains code, a trained model in `models/`, synthetic examples,
tests, Develop/Assure PDFs and aggregate results. The original survey CSV,
generated Parquet and private respondent-level checkpoints are not distributed.
[Download the Joint EVS/WVS v5.0 CSV from the official source](https://www.worldvaluessurvey.org/WVSEVSjoint2017.jsp).
On that page, scroll to **Data download**, then select **CSV: EVS_WVS_Joint_v5.0 CSV**.
The [step-by-step data guide](data/README.md) shows which file to choose, where
to put it and how to generate and verify Parquet. The validation hand-in provides
this download route instead of bundling the dataset.

`git clone` downloads the project. Python installation makes its code and
commands available. A wheel (`.whl`) contains the Python code; the trained
model, reports and datasets are separate files. The submission ZIP additionally
contains a wheel, but installing from the project folder is sufficient.

The model remains a **historical research reference with limits**. In particular,
the Assure reports flag weak groups, broad individual uncertainty and sparse
input combinations. Supported inputs do not imply unrestricted approval for use.

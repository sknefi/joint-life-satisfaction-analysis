# Prediction input and output

[Start here](../README.md) · [Code guide](CODE_GUIDE.md)

## Start with the example

Copy [examples/respondents.csv](../examples/respondents.csv), keep its header,
and replace the rows with your profiles. One row represents one respondent.
The country is required; other fields may be blank.

```text
X001,X003,X025R,X028,X047E_EVS5,A009,A165,A173,cntry_AN
```

| Column | Meaning | Accepted values |
|---|---|---|
| `X001` | Sex | 1 male, 2 female |
| `X003` | Age | Integers 18-82; **82 represents 82 or older** |
| `X025R` | Education | 1 lower, 2 middle, 3 upper |
| `X028` | Employment | 1 full-time, 2 part-time, 3 self-employed, 4 retired, 5 homemaker, 6 student, 7 unemployed, 8 other |
| `X047E_EVS5` | Net household-income decile | 1 lowest through 10 highest; enter a decile, not a currency amount |
| `A009` | Self-reported health | 1 very good, 2 good, 3 fair, 4 poor, 5 very poor |
| `A165` | Trust in other people | 1 most can be trusted, 2 cannot be too careful |
| `A173` | Perceived control over life | Integers 1-10, from none to a great deal |
| `cntry_AN` | Country code | One of the 30 supported codes below |

Blank values and the official codes -1 to -5 are treated as missing by the saved
pipeline. Country cannot be missing. Age is top-coded: a person aged 85 uses
the survey's 82+ code, not an input value of 85. Follow the official variable
definitions in the codebook referenced by [data/README.md](../data/README.md).

Supported historical country contexts:

```text
AL AM AZ BA BG BY CH CZ DE DK EE ES FI GE HR HU IS IT
LV ME NL NO PL PT RO RU SE SI SK UA
```

AT, FR, GB, LT, MK and RS were held out for Assure's transfer test. The public
predictor still rejects them. Other countries are also unsupported.

## Run the command

After the setup in the main README, run from the project folder:

```bash
.venv-assure/bin/evs-predict --input respondents.csv --output predictions.csv
```

For the supplied example, `make demo` saves `examples/predictions.csv`.
If running from another directory, pass an absolute model path:

```bash
/path/to/project/.venv-assure/bin/evs-predict --model /path/to/project/models/evs_v0_1_0.joblib --input respondents.csv --output predictions.csv
```

## Read the output

The output preserves input row order. It contains:

| Column | Meaning |
|---|---|
| `predicted_score` | Median of the predicted 1-10 distribution |
| `probability_high_7_10` | Probability that the answer is 7, 8, 9 or 10 |
| `p_1` through `p_10` | Probability of each possible answer; together they sum to 1 |

The three example profiles produce scores **8, 6, 9**, with high-satisfaction
probabilities approximately **84.75%, 44.84%, 94.47%**.

The command rejects missing columns, unknown countries, invalid/fractional codes,
nonnumeric values, extra columns and the target `A170` or administrative fields.
It validates the batch before replacing an output and refuses to overwrite the
input file. A blank income is accepted without a new warning; inspect missingness
yourself rather than treating an accepted input as proof of reliability.

These are historical research predictions. A distribution is not an individual
confidence guarantee. Changing a respondent's job or income does not estimate
the causal effect of that change. Read the Assure reports before interpreting
predictions for particular groups or unusual profiles.

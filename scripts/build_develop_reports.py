#!/usr/bin/env python3
"""Build readable Develop reports from saved results only; never refit models."""

import argparse
from html import escape
import json
from pathlib import Path

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
NAVY, TEAL = "#15324A", "#168C8C"
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.1, leading=12.1,
                      spaceAfter=6, textColor=colors.HexColor("#23313B"))
SMALL = ParagraphStyle("small", parent=BODY, fontSize=7.9, leading=10.4, spaceAfter=5)
HEADING = ParagraphStyle("heading", parent=BODY, fontName="Helvetica-Bold", fontSize=10.5,
                         leading=13, spaceBefore=7, spaceAfter=5, keepWithNext=True,
                         textColor=colors.HexColor(NAVY))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.7, leading=10.1, spaceAfter=0)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
CODE = ParagraphStyle("code", parent=SMALL, fontName="Courier", fontSize=7.8,
                      leading=10.5, backColor=colors.HexColor("#F0F6F7"), borderPadding=6, spaceAfter=9)
REPO = "https://github.com/sknefi/joint-life-satisfaction-analysis"


def read(name):
    return json.loads((ROOT/"02_develop/results"/name).read_text())


def p(text, small=False):
    return ("p", text, small)


def h(text):
    return ("h", text)


def table(headers, rows, widths):
    return ("table", headers, rows, widths)


def reference():
    return p(f"Source: EVS/WVS, Joint EVS/WVS 2017-2022, ZA7505 v5.0.0, doi:10.4232/1.14320. "
             f"Code, saved results and full instructions: <link href='{REPO}#readme' color='{TEAL}'>project README</link> and 02_develop/results/.", True)


def render(part, subtitle, pages):
    width = A4[0]-72
    story = []; markdown = [f"# Model Development Report - Part {part}: {subtitle}"]
    for index, blocks in enumerate(pages):
        if index:
            story.append(PageBreak()); markdown.append("---")
        for block in blocks:
            if block[0] == "h":
                story.append(Paragraph(block[1], HEADING)); markdown.append("## "+block[1])
            elif block[0] == "p":
                story.append(Paragraph(block[1], SMALL if block[2] else BODY)); markdown.append(block[1])
            elif block[0] == "code":
                story.append(Paragraph(escape(block[1]).replace("\n", "<br/>"), CODE))
                markdown.append("```bash\n"+block[1]+"\n```")
            elif block[0] == "image":
                story.append(Image(str(block[1]), width=block[2], height=block[3]))
                markdown.append(f"![{block[4]}](../figures/{block[1].name})")
            else:
                _, headers, rows, fractions = block
                cells = [[Paragraph(str(v), HEAD) for v in headers]]
                cells += [[Paragraph(str(v), CELL) for v in row] for row in rows]
                item = Table(cells, colWidths=[width*f for f in fractions], repeatRows=1, hAlign="LEFT")
                item.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F0F6F7"), colors.white]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
                story.extend([item, Spacer(1, 6)])
                markdown.extend(["| "+" | ".join(headers)+" |", "|"+"---|"*len(headers),
                                 *("| "+" | ".join(map(str, row))+" |" for row in rows)])
    def decorate(canvas, doc):
        w, height = A4; canvas.saveState()
        canvas.setFillColor(colors.HexColor(NAVY)); canvas.rect(36, height-83, w-72, 51, fill=True, stroke=False)
        canvas.setFillColor(colors.white); canvas.setFont("Helvetica-Bold", 13)
        roman = {1:"I", 2:"II", 3:"III"}[part]
        canvas.drawString(47, height-51, f"Model Development Report - Part {roman}")
        canvas.setFont("Helvetica", 9); canvas.drawString(47, height-66, subtitle)
        canvas.setFillColor(colors.HexColor(TEAL)); canvas.rect(36, height-86, w-72, 3, fill=True, stroke=False)
        canvas.setFillColor(colors.HexColor("#60717C")); canvas.setFont("Helvetica", 6.5)
        canvas.drawString(36, 25, "Filip Karika | 4EK481 / 4EK666 | Winter semester 2026 | EVS 2017-2021")
        canvas.drawRightString(w-36, 25, f"Page {doc.page}"); canvas.restoreState()
    output = ROOT/f"02_develop/output/filip_karika_model_development_report_part_{part}.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(output), pagesize=A4, leftMargin=36, rightMargin=36,
        topMargin=100, bottomMargin=42, title=f"Model Development Part {part}: {subtitle}",
        author="Filip Karika", invariant=1).build(story, onFirstPage=decorate, onLaterPages=decorate)
    count = len(PdfReader(output).pages)
    if count != len(pages):
        raise RuntimeError(f"Part {part}: expected {len(pages)} pages, got {count}; repair layout.")
    source = ROOT/f"02_develop/report/model_development_report_part_{part}.md"
    source.parent.mkdir(parents=True, exist_ok=True); source.write_text("\n\n".join(markdown)+"\n")
    print(f"Created {output} ({count} pages)")


def part_one():
    pages = [[
        h("1. Three questions, three different goals"),
        p("We use the EVS part of Joint EVS/WVS v5.0.0: <b>59,438 respondents in 36 countries, surveyed in 2017-2021</b>. One row is one person, observed once. Life satisfaction A170 has ordered answers 1-10."),
        table(["Question", "Approach and reason", "Main assumption"], [
            ["Prediction: what will a new respondent answer?", "A median/frequency baseline and three classifiers. Compare a simple ordered model with two flexible tree methods.", "The non-target answers are available; new cases resemble the training population."],
            ["Inference: how common is satisfaction 7-10, and how do groups differ?", "Weighted proportions and income/employment gaps, with bootstrap uncertainty.", "The sample and weights inform the stated population; selection and dependence are adequately handled."],
            ["Causality: what is the effect of obtaining paid work?", "Not identifiable from this survey. Plan a longitudinal study or target trial.", "Pre-job confounders, timing, comparable groups and a well-defined treatment are needed."],
        ], [.25, .44, .31]),
        h("2. Prediction: why these candidates?"),
        p("Each approach returns ten probabilities. The point prediction is their <b>median</b>. Our main score is <b>MAE</b>: average absolute error in satisfaction points; lower is better. Treating score distances numerically is a working approximation."),
        table(["Model and idea", "Assumption and likely failure", "Repair and verdict"], [
            ["Baseline: give everyone the training distribution and its median.", "Overall response frequencies transfer. Ignoring personal differences creates bias but little fitting variance.", "Keep it as the minimum benchmark. <b>Assumptions plausible as a reference.</b>"],
            ["Ordinal logistic + L2: one weighted score and ordered cutoffs.", "Effects are additive and shared across cutoffs. Missing bends/interactions causes bias; too many weights adds variance.", "Use age squared and penalize large weights with L2; compare flexible models. <b>Assumptions plausible, with a shared-effect risk.</b>"],
            ["Random forest: average 200 decision trees.", "Enough examples support useful splits and interactions. Deep trees or sparse groups add variance; extremes may be flattened.", "Limit depth and require larger leaves. <b>Assumptions plausible with regularization.</b>"],
            ["Histogram boosting: add small trees to improve predictions.", "Shallow interactions capture signal. Too much flexibility overfits; new contexts need validation.", "Tune learning rate, leaf size and L2; stop early. <b>Assumptions plausible for represented contexts.</b>"],
        ], [.27, .39, .34]),
        p("<b>What they optimize:</b> the baseline median minimizes absolute error; probabilities are training frequencies. The ordinal model uses nine threshold-logistic losses plus an L2 penalty (not exact ordered-logit likelihood). Forest uses Gini split impurity; boosting uses multiclass log loss. The two tree classifiers do not enforce outcome order during fitting.", True),
        p("<b>Expected ranking:</b> boosting may capture health/control/income interactions best. Ordinal may compete when survey noise limits useful complexity. Forest provides an averaging alternative. Similar CV errors, weak calibration or poor country transfer would change this expectation."),
    ], [
        h("3. Inputs and validation: keep evaluation separate"),
        p("Inputs are sex, age, education, employment, household-income decile, health, trust, perceived control and country. We predict after the non-target questionnaire is answered, for research use. A170, IDs, weights, dates, year and interview mode are excluded. Happiness is a separate near-proxy sensitivity; demographic-only and demographic/economic models check simpler input sets."),
        p("Age and age squared use training-fold median imputation and standardization, with a missing-age flag. Other codes become category indicators, including missingness. <b>Age 82 means 82+</b>. Missing targets are excluded from learning; missing predictors are retained. The source CSV is unchanged.", True),
        p("With seed 42, reserve <b>six whole countries</b> for transfer testing. Within the other 30, split valid respondents approximately 70% training, 10% production validation and 20% final test, stratified by country and outcome. In five-fold CV, train on four parts and validate on the fifth, refitting preprocessing each time. Country-group CV separately checks transfer within the training countries."),
        p("Choose lowest CV MAE; use RPS for exact ties and prefer ordinal if within one standard error of the best model. Keep the baseline if no candidate improves it. Log loss checks probability assigned to the true answer; RPS also respects answer order. Check calibration and group errors. Open production validation only after selection; final tests belong to Assure.", True),
        h("4. Inference: estimate descriptive population quantities"),
        p("<b>Revision from Define:</b> fitted inference covers the <b>30 training-country populations</b>, not all 36. We estimate satisfaction 7-10 among private-household adults in 2017-2021, plus high-income (deciles 9-10) minus low-income (1-2), and paid full/part-time work minus unemployment. These are associations."),
        p("Use weighted ratios. Within-country weights are gwght / pi, where pi is the known training retention rate in each country/outcome group. Pool using wght_eq1000 for roughly equal country size; compare pwght population-size weighting. These pooling rules answer different questions. Report counts and effective sample sizes; suppress groups below 30 raw or effective cases.", True),
        p("Use 1,000 respondent bootstrap draws within fixed countries. Missing survey-design and cluster identifiers may make intervals too narrow; income/target nonresponse and measurement error can bias estimates. More rows do not remove that bias. <b>Verdict for full design-based inference: violated and likely harmful.</b> Obtain design identifiers and better nonresponse information; meanwhile label intervals approximate."),
        h("5. Causality: the current data cannot identify the effect"),
        p("The question remains: for adults 18-64 unemployed at baseline, what is the effect on A170 at 12 months of entering paid work within three months? EVS has current employment and satisfaction once, without the required baseline or transition timing."),
        p("Better prior health can raise both employment and satisfaction, creating upward confounding; the net bias is unknown. Current income may be a mediator, so adjusting for it can remove part of the total effect. We need pre-treatment confounders, overlap, consistent treatment and no material spillovers. <b>Verdict: violated and likely harmful; repair the design.</b>", True),
        p("Follow initially unemployed adults over time, recording baseline well-being, health, job history and job entry. Then use a target-trial design with adjustment or a doubly robust estimator, checking overlap, balance and attrition. Identification comes before estimation; cross-fitting and a suitable outcome or propensity model address estimation. Randomizing a job-programme offer identifies the offer effect, not automatically employment's effect. <b>Effect and standard error: N/A.</b>", True),
        reference(),
    ]]
    render(1, "Candidates and assumptions | What we will model and why", pages)


def figures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = sorted((r for r in read("trials.json") if r["model"] == "ordinal"),
                  key=lambda r:r["parameters"]["alpha"])
    fig, ax = plt.subplots(figsize=(8, 2.15), layout="constrained")
    ax.errorbar([r["parameters"]["alpha"] for r in rows], [r["mae"] for r in rows],
                yerr=[r["mae_se"] for r in rows], color=TEAL, marker="o", capsize=3)
    ax.set_xscale("log"); ax.set_xlabel("L2 penalty alpha (stronger to the right)", fontsize=10)
    ax.set_ylabel("CV MAE (lower is better)", fontsize=10); ax.tick_params(labelsize=9)
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=.18)
    path = ROOT/"02_develop/figures/cv_curve_readable.png"; path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=210); plt.close(fig)
    return path


def part_two():
    selection, split = read("selection.json"), read("splits.json")
    ordinal, boost = read("ordinal_parameters.json"), read("boosting_parameters.json")
    loss, inference = read("loss_sensitivity.json"), read("inference.json")
    candidates = {r["model"]:r for r in selection["candidates"]}
    equal = next(r for r in inference["overall"] if r["value"] == "equal_country")
    rows = []
    labels = {"baseline":"Baseline", "ordinal":"Ordinal logistic", "forest":"Random forest", "boosting":"Boosting"}
    for name in ("baseline", "ordinal", "forest", "boosting"):
        r = candidates[name]; settings = r["parameters"]
        if name == "baseline":
            fit, criterion, tuning, optimizer = "Median 8; ten class frequencies", "Absolute-error median / empirical frequencies", "None", "Closed form; no iterative solver"
        elif name == "ordinal":
            fit, criterion = "81 coefficients and 9 ordered cutoffs", "Threshold logistic loss + L2"
            tuning = f"alpha {settings['alpha']}"
            optimizer = f"L-BFGS-B; {ordinal['iterations']} iterations; convergence check passed"
        elif name == "forest":
            fit, criterion = "200 trees", "Gini split impurity"
            tuning = f"Depth {settings['max_depth']}; leaf >= {settings['min_samples_leaf']}; features {settings['max_features']}"
            optimizer = "Greedy tree splits; bootstrap averaging; seed 42"
        else:
            fit, criterion = f"{boost['iterations']} rounds / {boost['trees']} trees", "Multiclass log loss"
            tuning = f"Rate {settings['learning_rate']}; leaves {settings['max_leaf_nodes']}; leaf >= {settings['min_samples_leaf']}; L2 {settings['l2_regularization']}"
            optimizer = "Histogram trees; early stopping; seed 42"
        rows.append([f"<b>{labels[name]}</b><br/>{fit}", criterion, tuning, optimizer,
                     f"{r['mae']:.3f}<br/>+/- {r['mae_se']:.3f}"])
    rows += [
        ["<b>Inference</b><br/>Weighted proportion", "Weighted ratio", "No tuning; pre-set groups", "Closed form; 1,000 bootstrap draws, seed 42", f"p={equal['estimate']:.3f}<br/>SE={equal['standard_error']:.4f}"],
        ["<b>Causality</b><br/>Effect and SE: N/A", "Not identified", "New data/design needed", "Not fitted", "N/A"],
    ]
    alt = read("alternative_criterion.json")
    grouped = {row["model"]:row for row in read("country_cv.json")}
    grouped_text = "; ".join(f"{labels[name]} {grouped[name]['mae']:.3f}" for name in labels)
    sensitivity = {row["specification"]:row for row in read("sensitivity.json")}
    continuity = read("define_continuity.json")
    ordinal_examples = (f"Ordinal weight examples: very poor health {ordinal['coefficients']['A009_5']:+.3f}, "
                        f"control 10/10 {ordinal['coefficients']['A173_10']:+.3f}. These shift a latent score, not A170 directly; "
                        "they are not causal effects. Full coefficients/cutoffs are saved in ordinal_parameters.json.")
    pages = [[
        h("1. Training summary: only training data guided the choice"),
        p("The original split is unchanged: <b>34,740 training</b>, 5,007 production-validation, 10,079 same-country final-test and 9,296 six-country final-test respondents. Another 316 lack a valid target. All tuning and inferential fitting use training data only; no final-test scores appear here."),
        table(["Approach / learned fit", "Training criterion", "Chosen settings", "Optimizer / check", "CV MAE<br/>+/- SE*"], rows, [.21, .18, .22, .24, .15]),
        p("<b>Boosting was selected:</b> its CV MAE is lowest, and ordinal is outside the one-SE preference band. Point scores are distribution medians; MAE measures error in satisfaction points. *SE is fold SD / sqrt(5), a descriptive tuning summary, not an independent-fold confidence interval. The inference cell instead shows its estimate and bootstrap SE.", True),
        p(ordinal_examples, True),
        h("2. Criteria: what changes when the loss changes?"),
        p("Log loss trains probabilities; MAE selects useful point predictions. All predictive fits are unweighted, without class balancing. For an additional loss check, fit the <b>same numeric linear model</b> with squared loss and Huber loss, keeping the five folds and clipping to 1-10 fixed."),
        table(["Alternative fitting loss", "CV MAE", "CV MSE"], [
            ["Squared loss: targets a conditional mean", f"{loss['squared']['mae']:.4f}", f"{loss['squared']['mse']:.4f}"],
            ["Huber, delta=1: limits the influence of large residuals", f"{loss['huber']['mae']:.4f}", f"{loss['huber']['mse']:.4f}"],
        ], [.60, .20, .20]),
        p(f"Huber slightly lowers MAE but raises MSE. Mean absolute prediction change is {loss['mean_absolute_prediction_change']:.3f} points (95th percentile {loss['p95_absolute_prediction_change']:.3f}). This later, training-only audit uses numeric score distances. It changes no primary candidate, winner or validation rule."),
        p(f"An extra forest check changes Gini to entropy with other settings fixed: CV MAE {alt['primary']['mae']:.4f} to {alt['alternative']['mae']:.4f}. These are local split criteria, not global forest likelihoods. No test or production-validation data select either alternative.", True),
    ], [
        h("3. Tuning: compare on the same training folds"),
        p("Five-fold within-country CV refits encoding, imputation and scaling in every fold. Initial grids: ordinal alpha {0.1,1,10,100}; forest depth {6,10}, minimum leaf {20,50}, features {sqrt,0.7}, with 200 trees. Boosting tests eight seeded combinations of rate {0.05,0.1}, leaves {7,15}, minimum leaf {50,100} and L2 {0,1}.", True),
        p("One boundary extension checks ordinal 0.01, forest depth 14/leaf 10 and boosting leaves 23/leaf 25. This is a bounded search, not proof of a global optimum. The curve shows the ordinal penalty: stronger shrinkage is to the right; lower MAE is better.", True),
        ("image", ROOT/"02_develop/figures/cv_curve_readable.png", 430, 116, "Training-only ordinal CV; bars show fold SE"),
        p("Bars show fold SE, not individual prediction uncertainty. Country-group CV is a secondary check: "+grouped_text+" MAE. It is not nested CV or a test of the six held-out countries.", True),
        p(f"Input sensitivity, without retuning: CV MAE {sensitivity['with_happiness']['mae']:.3f} with happiness, {sensitivity['demographic_economic']['mae']:.3f} with demographic/economic inputs, {continuity['demographics_only_cv']['mae']:.3f} with demographics only. Happiness closely overlaps the target; these checks do not replace the primary model.", True),
        h("4. Optimizer: check how fitting stopped"),
        p(f"<b>Ordinal:</b> L-BFGS-B, analytic gradient, ordered cutoff constraints; start with zero slopes and empirical cumulative-logit cutoffs. Initial cap 2,000, ftol=1e-9, gtol=1e-5; stricter retry if needed. Converged in {ordinal['iterations']} iterations; objective {ordinal['objective']:.2f}, projected gradient per row {ordinal['projected_gradient_per_row']:.2g}. <b>Boosting:</b> at most 200 rounds, 15% internal fold validation, patience 15, tol=1e-7; final {boost['iterations']} rounds, validation loss {boost['validation_loss_initial']:.4f} to {boost['validation_loss_final']:.4f}.", True),
        p(optimizer_addendum(), True),
        h("5. Inference: proportions and gaps, not causal effects"),
        table(["Training-country summary", "Estimate", "SE", "Approx. 95% interval"], inference_rows(inference), [.39, .16, .15, .30]),
        p("All ratios use training cases in 30 countries. Within-country weights are gwght/pi, correcting the known country/outcome split retention; pooling adds wght_eq1000 or pwght. SEs and intervals use 1,000 respondent bootstraps within fixed countries. Missing survey design, nonresponse and measurement bias remain; intervals are approximate. Groups below 30 raw/effective cases are suppressed.", True),
        p("Income is missing for 14.70% of the original EVS subset. In the training-country sensitivity, high satisfaction is 70.85% with observed income versus 72.89% with missing income; this diagnoses selection, not an MNAR correction. <b>Causal effect and SE remain N/A:</b> EVS lacks the baseline transition and 12-month outcome.", True),
        p("Software: Python 3.12.14; scikit-learn 1.9.1 RandomForestClassifier / HistGradientBoostingClassifier; NumPy 2.5.4; SciPy 1.18.1 minimize / lstsq. Full settings, coefficients and diagnostics: 02_develop/results/. Seed 42. Source: doi:10.4232/1.14320.", True),
    ]]
    render(2, "Training and tuning | What we fitted and what we learned", pages)


def optimizer_addendum():
    loss = read("loss_sensitivity.json")["full_training_parameters"]
    seeds = read("seed_stability_extended.json")
    ranges = []
    for name in ("forest", "boosting"):
        values = [r for r in seeds if r["model"] == name]
        mae = [r["cv_mae"] for r in values]; criterion = [r["training_log_loss"] for r in values]
        ranges.append(f"{name} CV MAE {min(mae):.4f}-{max(mae):.4f}; best training log loss {min(criterion):.4f}, spread {max(criterion)-min(criterion):.4f}")
    return (f"<b>OLS/Huber:</b> rank {loss['rank']}; OLS is closed form, Huber starts at OLS and uses L-BFGS-B, delta=1, maxiter=3000, ftol=1e-12, gtol=1e-7. Huber converged in {loss['huber_iterations']} iterations, objective {loss['huber_objective']:.4f}, max gradient {loss['huber_gradient_max']:.2g}. "
            "Convex fits need no random starts. Trees use greedy splits, not a global-optimum solver. Seeds 42/2026/2027: "+"; ".join(ranges)+". No reselection.")


def inference_rows(inference):
    labels = {"unweighted":"Unweighted proportion", "equal_country":"Equal-country-size weighted proportion",
              "population":"Population-size weighted proportion"}
    rows = [[labels[r["value"]], f"{100*r['estimate']:.2f}%", f"{100*r['standard_error']:.2f} pp",
             f"{100*r['ci_low']:.2f}-{100*r['ci_high']:.2f}%"] for r in inference["overall"]]
    contrast_labels = {"income_high_minus_low":"High minus low income", "paid_minus_unemployed":"Paid work minus unemployment"}
    contrast_labels["income_high_minus_low"] = "Income deciles 9-10 minus 1-2"
    rows += [[contrast_labels[r["contrast"]], f"+{100*r['estimate']:.2f} pp", f"{100*r['standard_error']:.2f} pp",
              f"{100*r['ci_low']:.2f}-{100*r['ci_high']:.2f} pp"] for r in inference["contrasts"]]
    return rows


def part_three():
    validation, checks = read("production_validation.json"), read("production_checks.json")
    pages = [[
        h("1. A saved model that another person can use"),
        p("The product is an installable Python project for students and researchers. It predicts historical EVS-style life satisfaction from a new respondent's answers. Package v0.1.2 contains the <b>unchanged v0.1.0 boosting model and fitted preprocessing</b>. There is no website or deployment."),
        p(f"Repository: <link href='{REPO}' color='{TEAL}'>{REPO}</link>. Private access is required; alternatively use the supplied ZIP. The model is in models/; a Python wheel installs the code only."),
        h("2. Install once, then try three invented profiles"),
        p("Use Python <b>3.12.14</b> on macOS/Linux. Clone and enter the project, or extract the ZIP and skip the first two commands. The quickstart uses the dedicated .venv-assure environment; it needs no survey data."),
        ("code", f"git clone {REPO}.git\ncd joint-life-satisfaction-analysis\nmake assure-setup\nmake demo\nmake assure-check"),
        p("Expected demo message: <b>Predicted 3 respondents; saved examples/predictions.csv.</b> The scores are <b>8, 6 and 9</b>. Open the CSV to see probabilities as well."),
        ("code", ".venv-assure/bin/evs-predict --input respondents.csv --output predictions.csv"),
        p("<b>Complete instructions are in README.md:</b> installation, the input-code table, examples, tests, data download and CSV-to-Parquet conversion. docs/CODE_GUIDE.md maps the code; notebooks/quickstart.ipynb is an executed walkthrough. Raw data and Parquet are obtained/generated separately and excluded from the ZIP."),
        h("3. Clear input and output"),
        p("Required CSV columns: <b>X001, X003, X025R, X028, X047E_EVS5, A009, A165, A173, cntry_AN</b>. Use survey codes, not currency amounts. Blank values and -1 to -5 are treated as missing; country is required and restricted to the 30 training countries. Age is 18-82, with 82 meaning 82+."),
        p("Output: predicted_score (distribution median), probability_high_7_10, and p_1 through p_10. The command rejects the target A170, administrative/extra columns, unsupported countries and invalid values. It validates the batch before replacing output and refuses to overwrite the input.", True),
        h("4. Evidence that it works"),
        table(["Check", "Result / meaning"], [
            ["Same model answers", f"{checks['synthetic_cases']} saved synthetic cases match; maximum probability difference {checks['max_probability_difference']:.0f}. Class order, sums and installed-command round-trip checked."],
            ["Input and leakage tests", "Synthetic tests pass for missingness, malformed codes, unknown countries, target exclusion, split isolation and fold-local preprocessing."],
            ["Installation and notebook", "Clean installed-wheel check passed; example notebook executed. GitHub Actions workflow runs tests after code changes; local results are reported here."],
            ["Frozen production validation", f"{validation['n']:,} cases; MAE {validation['scores']['mae']:.3f}, log loss {validation['scores']['log_loss']:.3f}, RPS {validation['scores']['rps']:.4f}. Opened after selection; never used to tune the winner."],
        ], [.29, .71]),
        h("5. Limits and maintenance"),
        p("Probabilities are model estimates, not guaranteed individual intervals or causal effects. Missing income is accepted without a new warning. Restrict use to historical EVS-style contexts; review missingness and country-level errors. New periods, countries or questionnaires need fresh validation before retraining/versioning. Final-test evaluation is documented separately in Assure."),
        reference(),
    ]]
    render(3, "A reusable research tool | Install, predict and verify", pages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=("1", "2", "3", "all"), default="all")
    args = parser.parse_args()
    if args.part in ("1", "all"):
        part_one()
    if args.part in ("2", "all"):
        figures(); part_two()
    if args.part in ("3", "all"):
        part_three()

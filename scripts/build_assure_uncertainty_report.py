#!/usr/bin/env python3
"""Build the one-page Part II report from aggregate files only."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from evs_assure.protocol import sha256, write_json

ROOT = Path(__file__).resolve().parents[1]
NAVY, TEAL = "#15324A", "#168C8C"
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=8.8, leading=11.4,
                      spaceAfter=5, textColor=colors.HexColor("#23313B"))
SMALL = ParagraphStyle("small", parent=BODY, fontSize=7.4, leading=9.4, spaceAfter=4)
HEADING = ParagraphStyle("heading", parent=BODY, fontName="Helvetica-Bold", fontSize=10.2,
                         leading=13, spaceBefore=6, spaceAfter=5, keepWithNext=True,
                         textColor=colors.HexColor(NAVY))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.4, leading=9.2, spaceAfter=0)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)


def figure(bins, output):
    fig, axes = plt.subplots(1, 2, figsize=(8, 2.45), layout="constrained")
    for ax, group, title in zip(axes, ("same_country_test", "country_test"),
                               ("30 known countries", "Six unseen countries")):
        rows = bins[(bins.group == group) & bins.plotted].sort_values("predicted")
        ax.plot([0, 1], [0, 1], "--", color="#84929B", lw=1, label="Perfect calibration")
        ax.errorbar(rows.predicted, rows.observed,
                    yerr=[rows.observed-rows.observed_low, rows.observed_high-rows.observed],
                    fmt="o-", color=TEAL, lw=1.2, ms=3, capsize=2, label="Observed (95% interval)")
        ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Predicted probability of score 7-10",
               ylabel="Observed share with score 7-10")
        ax.set_title(title, fontsize=9, loc="left", color=NAVY)
        ax.tick_params(labelsize=7)
        ax.xaxis.label.set_size(7); ax.yaxis.label.set_size(7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.15)
    axes[0].legend(fontsize=6, loc="upper left")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=210); plt.close(fig)


def build():
    folder = ROOT/"03_assure/results/part2"
    manifest = json.loads((folder/"manifest.json").read_text())
    if sha256(ROOT/"03_assure/protocol/part2_plan.json") != manifest["identity"]["plan_sha256"]:
        raise ValueError("Report and Part II protocol differ.")
    for name, digest in manifest["outputs"].items():
        if sha256(folder/name) != digest:
            raise ValueError(f"Part II aggregate changed: {name}")
    result = json.loads((folder/"uncertainty.json").read_text())
    groups = result["groups"]; main = groups["same_country_test"]; transfer = groups["country_test"]
    bins = pd.read_csv(folder/"calibration_bins.csv")
    picture = ROOT/"03_assure/figures/part2_probability_calibration.png"
    figure(bins, picture)
    width = A4[0]-72
    story = []; md = ["# Model Assurance Report - Part II: Uncertainty"]
    def heading(text):
        story.append(Paragraph(text, HEADING)); md.append("## "+text)
    def paragraph(text, small=False):
        story.append(Paragraph(text, SMALL if small else BODY)); md.append(text)
    heading("1. What the uncertainty means")
    paragraph("The frozen histogram gradient boosting model predicts ten probabilities for life satisfaction (A170, 1-10). Its point forecast is the distribution median. We use saved Part I predictions: <b>10,079 people in 30 known countries</b>, plus a separate test of <b>9,296 people in six unseen countries</b>. No model was retrained or recalibrated. This is a follow-up of Part I, not a new independent test.")
    paragraph("For each person, the 5th and 95th percentiles give a <b>nominal 90% prediction range for one new answer</b>. This is not a confidence interval for the mean. It is model-based, with no guaranteed coverage. Discrete scores can make its probability mass exceed 90%.")
    heading("2. Do the probabilities match reality?")
    story.append(Image(str(picture), width=width, height=width*2.45/8))
    md.append("![Calibration of high-satisfaction probabilities](../figures/part2_probability_calibration.png)")
    paragraph("Ten fixed probability bins compare predicted and observed high satisfaction (scores 7-10). A well-calibrated curve follows the diagonal. Only bins with at least 30 people are plotted; every nonempty bin contributes to ECE, the weighted average absolute calibration gap. Lower ECE is better; it depends on binning and sample size.", True)
    headers = ["Test group", "People", "Mean predicted<br/>7-10 (%)", "Observed<br/>7-10 (%)", "ECE<br/>(pp)", "Range coverage<br/>(%, 95% interval)", "Mean range<br/>span"]
    rows = []
    for label, name in (("same_country_test", "Known countries"), ("country_test", "Unseen countries"),
                        ("GE", "Georgia*"), ("AL", "Albania*")):
        r = groups[label]; cov = r["coverage"]
        rows.append([name, f"{r['n']:,}", f"{100*r['predicted_high']['estimate']:.1f}",
                     f"{100*r['observed_high']['estimate']:.1f}", f"{100*r['ece']['estimate']:.2f}",
                     f"{100*cov['estimate']:.1f} [{100*cov['interval'][0]:.1f}, {100*cov['interval'][1]:.1f}]",
                     f"{r['span']['estimate']:.2f}"])
    cells = [[Paragraph(v, HEAD) for v in headers]] + [[Paragraph(v, CELL) for v in row] for row in rows]
    table = Table(cells, colWidths=[width*x for x in [.21, .08, .14, .13, .08, .23, .13]], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F0F6F7"), colors.white]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
    story.extend([table, Spacer(1, 4)])
    md.extend(["| "+" | ".join(headers)+" |", "|"+"---|"*len(headers),
               *("| "+" | ".join(row)+" |" for row in rows)])
    paragraph("Span = upper minus lower score, in satisfaction points; pp = percentage points. *Georgia and Albania are subsets of the known-country test, selected after their high errors in Part I. These are exploratory checks, not independent tests.", True)
    paragraph(f"Overall high-satisfaction probabilities are reasonably close to observed frequencies. We also checked each of the ten scores separately; their mean ECE is {100*main['macro_class_ece']:.2f} pp on the main test (full tables in the repository). <b>The prediction ranges are broad:</b> main-test coverage is {100*main['coverage']['estimate']:.1f}%, above nominal 90%, with mean model mass {100*main['model_mass']['estimate']:.1f}%. Georgia needs an average span of {groups['GE']['span']['estimate']:.2f} points. High coverage alone does not mean precise predictions.")
    heading("3. Limits and practical use")
    diff = {r["model"]: r for r in result["disagreement"]}
    paragraph(f"The 95% intervals use 2,000 paired bootstrap resamples within countries, with fixed country sizes and equal respondent weights. They are approximate, pointwise and conditional on the fitted model; missing survey-design information may make them too narrow. Bootstrap resampling here measures evaluation uncertainty, not uncertainty in fitted parameters. The champion's median differs from forest by {diff['forest']['mean_absolute_median_difference']:.2f} points on average, and from ordinal regression by {diff['ordinal']['mean_absolute_median_difference']:.2f}; model choice still matters.", True)
    contrasts = {r["contrast"]: r for r in result["inference_reference"]["contrasts"]}
    inc = contrasts["income_high_minus_low"]; emp = contrasts["paid_minus_unemployed"]
    paragraph(f"Existing training-only descriptive gaps remain: high versus low income {100*inc['estimate']:.2f} pp [95%: {100*inc['ci_low']:.2f}, {100*inc['ci_high']:.2f}]; paid work versus unemployment {100*emp['estimate']:.2f} pp [{100*emp['ci_low']:.2f}, {100*emp['ci_high']:.2f}]. These approximate confidence intervals describe weighted population gaps. The causal effect of getting a job and its interval remain unidentified.", True)
    paragraph("<b>Keep the Part I restrictions.</b> Overall calibration does not approve every subgroup or future survey wave. Georgia and Albania have larger calibration gaps and small samples. Show probabilities and ranges alongside point scores; do not treat them as certainty about an individual.")
    paragraph("Reproduce: make assure-uncertainty; make assure-uncertainty-report. Inputs and full instructions: README.md and 03_assure/README.md. Source: EVS/WVS, ZA7505 v5.0.0, doi:10.4232/1.14320.", True)
    def decorate(canvas, doc):
        w, h = A4; canvas.saveState()
        canvas.setFillColor(colors.HexColor(NAVY)); canvas.rect(36, h-83, w-72, 51, fill=True, stroke=False)
        canvas.setFillColor(colors.white); canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(47, h-51, "Model Assurance Report - Part II")
        canvas.setFont("Helvetica", 9); canvas.drawString(47, h-66, "Uncertainty | EVS life satisfaction")
        canvas.setFillColor(colors.HexColor(TEAL)); canvas.rect(36, h-86, w-72, 3, fill=True, stroke=False)
        canvas.setFillColor(colors.HexColor("#60717C")); canvas.setFont("Helvetica", 6.5)
        canvas.drawString(36, 25, "Filip Karika | 4EK481 / 4EK666 | Winter semester 2026 | EVS 2017-2021")
        canvas.drawRightString(w-36, 25, f"Page {doc.page}"); canvas.restoreState()
    output = ROOT/"03_assure/output/filip_karika_model_assurance_report_part_2.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(output), pagesize=A4, leftMargin=36, rightMargin=36,
                      topMargin=100, bottomMargin=40, title="Model Assurance Part II: Uncertainty",
                      author="Filip Karika", invariant=1).build(story, onFirstPage=decorate, onLaterPages=decorate)
    pages = len(PdfReader(output).pages)
    if pages != 1:
        raise RuntimeError(f"Expected one page; got {pages}. Repair layout.")
    source = ROOT/"03_assure/report/model_assurance_report_part_2.md"
    source.parent.mkdir(parents=True, exist_ok=True); source.write_text("\n\n".join(md)+"\n")
    write_json(folder/"report_checks.json", {"pdf_pages": pages, "pdf_sha256": sha256(output),
                                          "aggregate_manifest_sha256": sha256(folder/"manifest.json")})
    print(f"Created {output} ({pages} page)")


if __name__ == "__main__":
    build()

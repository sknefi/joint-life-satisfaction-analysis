#!/usr/bin/env python3
"""Build the concise Part III PDF from saved aggregates and invented profiles."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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
SMALL = ParagraphStyle("small", parent=BODY, fontSize=7.5, leading=9.6, spaceAfter=4)
HEADING = ParagraphStyle("heading", parent=BODY, fontName="Helvetica-Bold", fontSize=10.2,
                         leading=13, spaceBefore=6, spaceAfter=5, keepWithNext=True,
                         textColor=colors.HexColor(NAVY))
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.5, leading=9.3, spaceAfter=0)
HEAD = ParagraphStyle("head", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)


def figure(profiles, output):
    cases = {r["case"]: r for r in profiles}
    fig, ax = plt.subplots(figsize=(8, 1.8), layout="constrained")
    x = np.arange(1, 11)
    for offset, name, label, colour in ((-.18, "reference", "Reference: paid work, income decile 6", NAVY),
                                       (.18, "economic_stress", "Stress: unemployed, income decile 2", TEAL)):
        ax.bar(x+offset, [100*cases[name][f"p_{i}"] for i in x], width=.35, label=label, color=colour)
    ax.set_xticks(x); ax.set_xlabel("Possible life-satisfaction answer (1-10)", fontsize=8)
    ax.set_ylabel("Predicted probability (%)", fontsize=8)
    ax.tick_params(labelsize=7); ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=.15); ax.set_axisbelow(True)
    ax.legend(fontsize=7, loc="upper left", frameon=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=210); plt.close(fig)


def build():
    folder = ROOT/"03_assure/results/part3"
    manifest = json.loads((folder/"manifest.json").read_text())
    if sha256(ROOT/"03_assure/protocol/part3_plan.json") != manifest["identity"]["plan_sha256"]:
        raise ValueError("Report and Part III protocol differ.")
    for name, digest in manifest["outputs"].items():
        if sha256(folder/name) != digest:
            raise ValueError(f"Part III aggregate changed: {name}")
    r = json.loads((folder/"stress.json").read_text())
    cases = {row["case"]: row for row in r["profiles"]}
    support = {row["field"]: row for row in r["training_support"]}
    age = support["X003"]
    picture = ROOT/"03_assure/figures/part3_economic_stress.png"
    figure(r["profiles"], picture)
    width = A4[0]-72; story = []; md = ["# Model Assurance Report - Part III: Stress"]
    def heading(text):
        story.append(Paragraph(text, HEADING)); md.append("## "+text)
    def paragraph(text, small=False):
        story.append(Paragraph(text, SMALL if small else BODY)); md.append(text)
    def categories(field):
        values = support[field]["categories"]
        integers = [int(v) for v in values]
        if integers == list(range(min(integers), max(integers)+1)):
            return f"{min(integers)}-{max(integers)}"
        return ", ".join(map(str, integers))
    heading("1. Where the training data end")
    paragraph(f"We kept the Part I histogram gradient boosting champion unchanged. Support was measured on its <b>{r['training_n']:,} original training respondents in 30 countries</b>, without test outcomes. Observed age was {age['minimum']:.0f}-{age['maximum']:.0f}; <b>82 means 82+</b>, not exact age. Other inputs are survey categories: sex {categories('X001')}, education {categories('X025R')}, employment {categories('X028')}, household-income decile {categories('X047E_EVS5')}, health {categories('A009')}, trust {categories('A165')} and control {categories('A173')}. Missing codes are excluded from these ranges.")
    paragraph("Seen countries: "+", ".join(r["training_countries"])+". Complete ranges, categories and missing counts are in training_support.csv.", True)
    heading("2. Economic stress and a case outside support")
    paragraph("Our invented reference is a <b>45-year-old woman in Czechia</b>: middle education, full-time paid work, income decile 6, good health, cautious trust and control 7/10. The stress case changes only employment to unemployed and income to decile 2. This is a partial economic scenario, not a forecast of a recession or a causal job-loss effect.")
    headers = ["Synthetic case", "Point score", "P(score 7-10)", "90% range", "Training cell n", "Public API"]
    labels = [("reference", "Reference, CZ", "Accepted"), ("economic_stress", "Economic stress, CZ", "Accepted"),
              ("unseen_country", "Same reference in AT*", "Rejected"), ("missing_income", "Reference, income missing", "Accepted")]
    rows = []
    for key, label, status in labels:
        item = cases[key]
        rows.append([label, str(item["median"]), f"{100*item['probability_high']:.1f}%",
                     f"[{item['range_lower']}, {item['range_upper']}]", str(item["training_context_n"]), status])
    cells = [[Paragraph(value, HEAD) for value in headers]] + [[Paragraph(value, CELL) for value in row] for row in rows]
    table = Table(cells, colWidths=[width*x for x in [.32, .12, .17, .13, .14, .12]], repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F0F6F7"), colors.white]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
    story.extend([table, Spacer(1, 4)])
    md.extend(["| "+" | ".join(headers)+" |", "|"+"---|"*len(headers),
               *("| "+" | ".join(row)+" |" for row in rows)])
    paragraph("Point = distribution median. Ranges cover one possible answer, not the mean; they are model-based with no coverage guarantee. Cell n counts training people with the same country, employment and income only, not the whole profile. Invented cases have no known outcomes, so accuracy and coverage cannot be tested here.", True)
    story.append(Image(str(picture), width=width, height=width*1.8/8))
    md.append("![Frozen-model probabilities for reference and economic stress](../figures/part3_economic_stress.png)")
    paragraph(f"Stress moves the point score from {cases['reference']['median']} to {cases['economic_stress']['median']} and P(7-10) by {r['scenario_delta']['probability_high_pp']:.2f} percentage points. The direction is plausible, but only <b>{cases['economic_stress']['training_context_n']} Czech training cases</b> occupy that employment-income cell; this is weak local overlap.")
    paragraph("*Austria (AT) was absent from training. The displayed value is an <b>internal diagnostic only</b>: the public predictor refuses it. Identical profiles in unseen Austria and France receive identical encodings and probabilities because both country indicators become all zero. This is not a learned, locally validated Austrian forecast.", True)
    heading("3. Known limits and what to do")
    paragraph("<b>Country, overlap and time:</b> the Austrian case has no training country support, and the stress cell is sparse. Refuse unsupported countries; require review for sparse contexts. EVS 2017-2021 does not validate current conditions or a future recession.")
    paragraph(f"<b>Uncertain associations:</b> the stress range is [{cases['economic_stress']['range_lower']}, {cases['economic_stress']['range_upper']}]. Part I also found a wrong-way control response in {100*r['previous_evidence']['wrong_way_fraction']:.2f}% of {r['previous_evidence']['wrong_way_n']:,} profiles. Keep research-only use, show probabilities/ranges and avoid policy or individual certainty claims. Descriptive group gaps apply to observed historical groups; the causal employment effect is unidentified.")
    rejected = sum(item["status"] == "rejected" for item in r["broken_inputs"])
    paragraph(f"<b>Missing or wrong data:</b> missing income is accepted through the fitted missing category; it does not automatically produce a warning. All {rejected} invalid-input checks were rejected: absent column, invalid income code, income in currency units, age in months, unsupported country and nonnumeric income. Repair invalid inputs and flag accepted missingness for review; that review rule is a recommendation, not a new production feature.")
    paragraph("Reproduce: make assure-stress; make assure-stress-report. Full inputs, checks and instructions: README.md and 03_assure/README.md. Source: EVS/WVS, ZA7505 v5.0.0, doi:10.4232/1.14320.", True)
    def decorate(canvas, doc):
        w, h = A4; canvas.saveState()
        canvas.setFillColor(colors.HexColor(NAVY)); canvas.rect(36, h-83, w-72, 51, fill=True, stroke=False)
        canvas.setFillColor(colors.white); canvas.setFont("Helvetica-Bold", 13)
        canvas.drawString(47, h-51, "Model Assurance Report - Part III")
        canvas.setFont("Helvetica", 9); canvas.drawString(47, h-66, "Stress | EVS life satisfaction")
        canvas.setFillColor(colors.HexColor(TEAL)); canvas.rect(36, h-86, w-72, 3, fill=True, stroke=False)
        canvas.setFillColor(colors.HexColor("#60717C")); canvas.setFont("Helvetica", 6.5)
        canvas.drawString(36, 25, "Filip Karika | 4EK481 / 4EK666 | Winter semester 2026 | EVS 2017-2021")
        canvas.drawRightString(w-36, 25, f"Page {doc.page}"); canvas.restoreState()
    output = ROOT/"03_assure/output/filip_karika_model_assurance_report_part_3.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(output), pagesize=A4, leftMargin=36, rightMargin=36, topMargin=100, bottomMargin=40,
        title="Model Assurance Part III: Stress", author="Filip Karika", invariant=1).build(
        story, onFirstPage=decorate, onLaterPages=decorate)
    pages = len(PdfReader(output).pages)
    if pages != 1:
        raise RuntimeError(f"Expected one page; got {pages}. Repair layout.")
    source = ROOT/"03_assure/report/model_assurance_report_part_3.md"
    source.parent.mkdir(parents=True, exist_ok=True); source.write_text("\n\n".join(md)+"\n")
    write_json(folder/"report_checks.json", {"pdf_pages": pages, "pdf_sha256": sha256(output),
                                          "aggregate_manifest_sha256": sha256(folder/"manifest.json")})
    print(f"Created {output} ({pages} page)")


if __name__ == "__main__":
    build()

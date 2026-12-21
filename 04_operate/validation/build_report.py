"""Build the concise independent-validation PDF and its readable source."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                               Spacer, Table, TableStyle)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUTPUT = ROOT / 'output'
SOURCE = ROOT / 'report'
OUTPUT.mkdir(parents=True, exist_ok=True)
SOURCE.mkdir(parents=True, exist_ok=True)

summary = json.loads((HERE / 'summary.json').read_text())
runtime = json.loads((HERE / 'reperform_comparisons.json').read_text())
integration = json.loads((HERE / 'integration_checks.json').read_text())
assert summary['comparisons'] == 542 and summary['outside_tolerance'] == 0
assert runtime['notebooks_completed'] == ['09', '10', '11']
assert runtime['tables_match'] and runtime['individual_intervals_match']
assert integration['package_vs_analysis_max_probability_difference'] == 0

FINDINGS = [
    dict(id='F1', title='Individual uncertainty is stated too strongly', area='Qualitative', severity='Moderate',
         evidence="Assurance p.4 promises coverage of a patient's true risk and about +/-10 percentage points near the cut-off. Its 50 refits measure training-sample variability. Although the report acknowledges era drift, it does not establish individual coverage. Agreement with 1/10 observed group risks is not that test.",
         recommendation='Call these bootstrap variability bands; remove the individual coverage promise and retain the separate calibration assessment [1].'),
    dict(id='F2', title='An extreme prediction is not a proven lower bound', area='Qualitative', severity='Moderate',
         evidence='Assurance pp.6-7 calls extreme-case risks lower bounds. Rerunning confirms a flat response for one patient above CEA about 424 ng/ml, including at 100,000. This shows lack of extrapolation, without proving that the true risk is higher.',
         recommendation='Flag unsupported extrapolation for review. Remove the lower-bound claim unless additional assumptions and evidence justify it.'),
    dict(id='F3', title='The clinical trial is not a matched causal benchmark', area='Qualitative', severity='Moderate',
         evidence='Assurance p.3 uses disagreement with KEYNOTE-189 to prove hidden confounding. That trial studied pembrolizumab plus chemotherapy in nonsquamous lung cancer [2]. Here, 169/470 immunotherapy patients had no chemotherapy in the initial regimen, and 72/656 eligible patients had squamous cancer.',
         recommendation='Use the trial as context. Align populations and regimens before comparison; disagreement alone does not identify confounding.'),
    dict(id='F4', title='Four treatment assignments use future information', area='Qualitative', severity='Low',
         evidence='Development p.3 claims no immortal time. In cohorts.py:109-130, four of 470 immunotherapy patients start it 1-9 days after follow-up begins. They must survive to receive it [3]. Excluding them changes HR only from 0.985 to 0.982; this diagnostic is not a causal correction.',
         recommendation='Align assignment with time zero or use a valid grace-period design. Qualify the claim; day-42 analysis concerns survivors only.'),
]

COVERAGE = [
    ('Purpose, concept and documentation', 'Qualitative',
     'Predicts death within 12 months at the six-month visit, for five MSK cancer types. Reports, data and instructions are supplied. Research use is supported; clinical and causal claims remain restricted.'),
    ('Replication', 'Own recalculation + re-performed',
     '542 independent comparisons. Notebooks 09-11 rerun with locked libraries; all 15 result tables and 6,003 risk-band rows match. Full tuning searches were not rerun.'),
    ('Data quality and target', 'Own recalculation + source review',
     'Raw outcomes, first samples, cancer types and eras agree: 24,950 raw patients, 24,948 descriptive and 21,598 landmark. Missingness, ranges and uniqueness checked; 36% of test outcomes censored before 12 months.'),
    ('Leakage', 'Source review + re-performed tests',
     'No training/test patient overlap; preprocessing stays within folds. The day-182 cutoff test passes on 1,000 patients. Static NLP-field timing cannot be independently established. F4 concerns causal assignment.'),
    ('Representativeness', 'Own recalculation + re-performed',
     'One specialist centre; panel versions proxy time. PSI: 3 inputs above 0.25, 1 between 0.1 and 0.25, 91 below 0.1. No other-hospital evaluation is available.'),
    ('Method and training', 'Qualitative + own recalculation',
     'Reviewed objectives, folds, tuning and early stopping. Held-out fold scores match for all 14 combinations. Champion train/CV/test Brier: 0.0787/0.0991/0.0889. Cox assumptions remain approximate; weighting cannot remove unmeasured confounding.'),
    ('Performance and uncertainty', 'Own recalculation + re-performed',
     'Metrics, paired comparisons and survival intervals reproduce; all 50 refits rerun. KM/IPCW rely on independent censoring. Breast-cancer risk is overestimated by 3.3 points. See F1 for individual bands.'),
    ('Behaviour', 'Re-performed + use cases',
     'Reran sensitivity, extremes and missing-NLP scenarios. Pessimistic inputs raise mean risk from 18.6% to 36.4%. Missing NLP worsens Brier from 0.0889 to 0.1024 and lowers flags. See F2.'),
    ('Stability, fairness and complexity', 'Re-performed + exploratory recalculation',
     'Five seeds: Brier 0.0883-0.0898. Champion wins all five cancers. Sex/race calibration checked exploratorily; groups below 50 suppressed. No fairness certification. Complex models outperform the baseline; utility assumes 3:1 costs.'),
    ('Implementation and use', 'Re-performed + use cases',
     'All 44 tests pass (6 real-data). New public-API fit matches 6,003 risks exactly. CLI and save/load work; invalid inputs are refused. Human review and missing-feed monitoring remain necessary.'),
]

fontdir = Path(matplotlib.get_data_path()) / 'fonts/ttf'
pdfmetrics.registerFont(TTFont('DV', str(fontdir / 'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DV-Bold', str(fontdir / 'DejaVuSans-Bold.ttf')))
pdfmetrics.registerFontFamily('DV', normal='DV', bold='DV-Bold', italic='DV', boldItalic='DV-Bold')
NAVY, TEAL = colors.HexColor('#16324b'), colors.HexColor('#078b8c')
BODY = ParagraphStyle('body', fontName='DV', fontSize=10.4, leading=14.1, textColor=NAVY, spaceAfter=7)
SMALL = ParagraphStyle('small', parent=BODY, fontSize=9.4, leading=12.4, spaceAfter=5)
CELL = ParagraphStyle('cell', parent=BODY, fontSize=9.6, leading=12.7, spaceAfter=0)
HEAD = ParagraphStyle('head', parent=BODY, fontName='DV-Bold', fontSize=13.0, leading=17, spaceAfter=10)
FHEAD = ParagraphStyle('finding', parent=BODY, fontName='DV-Bold', fontSize=11.2, leading=15, spaceAfter=4)
TAG = ParagraphStyle('tag', parent=SMALL, textColor=TEAL)
WHITE = ParagraphStyle('white', parent=CELL, fontName='DV-Bold', textColor=colors.white)


def p(text, style=BODY):
    return Paragraph(text, style)


def table(rows, widths, header=True):
    wrapped = [[p(str(cell), WHITE if header and i == 0 else CELL) for cell in row] for i, row in enumerate(rows)]
    result = Table(wrapped, colWidths=widths, repeatRows=1 if header else 0, hAlign='LEFT')
    style = [('VALIGN', (0,0), (-1,-1), 'TOP'), ('LEFTPADDING',(0,0),(-1,-1),8),
             ('RIGHTPADDING',(0,0),(-1,-1),8), ('TOPPADDING',(0,0),(-1,-1),4),
             ('BOTTOMPADDING',(0,0),(-1,-1),4), ('LINEBELOW',(0,0),(-1,0),.8,TEAL)]
    if header:
        style.append(('BACKGROUND',(0,0),(-1,0),NAVY))
    for i in range(1 if header else 0,len(rows)):
        if i % 2:
            style.append(('BACKGROUND',(0,i),(-1,i),colors.HexColor('#eef4f7')))
    result.setStyle(TableStyle(style))
    return result


def page(canvas, doc):
    canvas.saveState()
    w,h=A4
    canvas.setFillColor(NAVY)
    canvas.rect(43,h-86,w-86,48,fill=1,stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont('DV-Bold',17)
    canvas.drawString(53,h-59,'Independent Validation Report')
    canvas.setFont('DV',8.4)
    canvas.drawString(53,h-75,'Filip Karika | Reviewed project: Ondřej Zetek, MSK-CHORD | 4EK481')
    canvas.setFillColor(TEAL)
    canvas.rect(43,h-89,w-86,3,fill=1,stroke=0)
    canvas.setFont('DV',8)
    canvas.setFillColor(NAVY)
    canvas.drawString(43,27,'MSK-CHORD | Independent review of the submitted reports, code and data')
    canvas.drawRightString(w-43,27,f'{doc.page}')
    canvas.restoreState()


story=[p('1. Findings', HEAD)]
for finding in FINDINGS:
    story.append(KeepTogether([
        p(f"{finding['id']}. {escape(finding['title'])}", FHEAD),
        p(f"{finding['area']} | Severity: {finding['severity']}", TAG),
        p('<b>Evidence and why it matters.</b> '+escape(finding['evidence'])),
        p('<b>Recommendation.</b> '+escape(finding['recommendation'])),
        Spacer(1,3),
    ]))
story += [p('References: standalone Development (10 pages) and Assurance (7 pages) PDFs. Findings concern interpretation or design; checked numerical outputs reproduce.',SMALL),PageBreak(),
          p('2. Coverage of the ten validation steps',HEAD)]
rows=[['Area and depth','Checks, evidence and limits']]
for name,depth,text in COVERAGE:
    rows.append([f'<b>{escape(name)}</b><br/>{escape(depth)}',escape(text)])
story.append(table(rows,[139,A4[0]-86-139]))
story += [Spacer(1,7),p('Tools: NumPy/Pandas/SciPy, source review, pytest, Python API and CLI. Re-performed = author’s code rerun; own recalculation = our separate implementation. Checks ran on Python 3.12; versions and commands are in the attached evidence bundle.',SMALL),PageBreak(),
          p('3. Reproduced results and overall assessment',HEAD),
          p('All 542 independent numerical comparisons are within recorded tolerances. The largest Cox-solver HR difference is 0.000035 and does not change the conclusion.')]
metrics=pd.read_csv(HERE/'independent_test_metrics.csv').set_index('candidate')
names=[('XGBoost (champion)','XGBoost, landmark'),('Elastic-net Cox','Elastic-net Cox'),('Neural network','Neural network'),('XGBoost, day 0','XGBoost, day 0'),('Kaplan-Meier by type','Kaplan-Meier baseline')]
rows=[['Candidate','Test Brier','Test AUC']]
for key,label in names:
    row=metrics.loc[key]
    rows.append([label,f'{row.brier:.4f}',f'{row.auc:.3f}'])
story += [table(rows,[A4[0]-86-170,85,85]),Spacer(1,10),
          p('<b>Meaning.</b> Brier measures probability error (lower is better); AUC measures ranking, not classification accuracy. Champion Brier improves by 36.1% over baseline. Mean risk: 18.65% predicted versus 17.92% observed. Split: 15,595 training and 6,003 test patients.'),
          p('<b>Other estimates.</b> Survival estimates reproduce for all five cancers. Primary treatment comparison: 24-month survival 37.30% versus 35.47%; difference +1.84 points (95% interval -7.80 to +12.06). HR: about 0.985 (0.767 to 1.244). These observational estimates do not identify a treatment effect.'),
          p('<b>Fresh execution.</b> All 44 tests pass. Public-API predictions match all 6,003 saved risks exactly. CLI and save/load work. Rerun notebooks 09-11 reproduce their tables and all individual interval values.'),
          p('<b>Decision.</b> Keep XGBoost as a research reference for the represented MSK patients. Address F1-F4 before stronger claims about individual certainty, extrapolation or treatment effects. Clinical deployment is not approved by this review.'),
          p('<b>Limits.</b> Full tuning searches and external-hospital evaluation were not rerun. Historical one-time use of the test set cannot be proved. All eight treatment point estimates were recalculated; bootstrap intervals only for the primary analysis. See the attached code/evidence README for commands and versions.',SMALL),
          p('<b>Terms.</b> HR: hazard ratio (1 = no association); KM: Kaplan-Meier survival estimator; IPCW: censoring weights; PSI: input drift; NLP: text-derived information; CEA: blood tumour marker; ECOG: functional status.',SMALL),
          p('Sources and evidence',HEAD),
          p('Reviewed: Zetek’s Definition, Development and Assurance reports, code and data. Evidence: number_checks.csv; reperform09-11.log; reperform_comparisons.json; package_tests.xml; integration_checks.json; design_checks.json; demographic_calibration.csv.',SMALL),
          p('[1] Van Calster et al. (2019), <i>Calibration: the Achilles heel of predictive analytics.</i> BMC Medicine 17:230. <link href="https://doi.org/10.1186/s12916-019-1466-7" color="#078b8c">doi:10.1186/s12916-019-1466-7</link>',SMALL),
          p('[2] Gandhi et al. (2018), <i>Pembrolizumab plus Chemotherapy in Metastatic Non-Small-Cell Lung Cancer.</i> NEJM 378:2078-2092. <link href="https://doi.org/10.1056/NEJMoa1801005" color="#078b8c">doi:10.1056/NEJMoa1801005</link>',SMALL),
          p('[3] Hernán et al. (2016), <i>Specifying a target trial prevents immortal time bias and other self-inflicted injuries in observational analyses.</i> J Clin Epidemiol 79:70-75. <link href="https://doi.org/10.1016/j.jclinepi.2016.04.014" color="#078b8c">doi:10.1016/j.jclinepi.2016.04.014</link>',SMALL)]

pdf=OUTPUT/'filip_karika_independent_validation_report.pdf'
doc=SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=43,rightMargin=43,topMargin=107,bottomMargin=46,
                      title='Independent Validation Report - MSK-CHORD',author='Filip Karika')
doc.build(story,onFirstPage=page,onLaterPages=page)

lines=['# Independent Validation Report','Reviewer: Filip Karika. Reviewed project: Ondřej Zetek, MSK-CHORD.','', '## 1. Findings','']
for f in FINDINGS:
    lines += [f"### {f['id']}. {f['title']}",f"Area: {f['area']}. Severity: {f['severity']}.",'',
              '**Evidence and why it matters.** '+f['evidence'],'','**Recommendation.** '+f['recommendation'],'']
lines += ['## 2. Validation coverage','', '| Area | Depth | Evidence and limits |','|---|---|---|']
lines += [f'| {name} | {depth} | {text} |' for name,depth,text in COVERAGE]
metric_lines = ['| Candidate | Test Brier | Test AUC |', '|---|---:|---:|']
metric_lines += [f'| {label} | {metrics.loc[key, "brier"]:.4f} | {metrics.loc[key, "auc"]:.3f} |' for key,label in names]
lines += ['', '## 3. Numerical results','',*metric_lines,'',
          'All 542 independent checks are within the recorded tolerances. All 44 package tests pass. Public API predictions match all 6,003 test risks exactly. Rerun notebooks 09-11 and their individual interval file match the hand-in.', '',
          'Decision: keep XGBoost as a bounded research reference; request F1-F4 changes before stronger individual, clinical or causal claims.', '',
          'Full hyperparameter searches and new external-hospital validation were not performed. All eight causal point estimates were recalculated; bootstrap CIs were rerun for the primary analysis only. See README and the evidence files for reproduction.', '',
          'Sources: supplied Definition, Development and Assurance reports; submitted code/data. Van Calster et al. (2019), doi:10.1186/s12916-019-1466-7. Gandhi et al. (2018), doi:10.1056/NEJMoa1801005. Hernán et al. (2016), doi:10.1016/j.jclinepi.2016.04.014.']
(SOURCE/'independent_validation_report.md').write_text('\n'.join(lines)+'\n')
print(pdf)

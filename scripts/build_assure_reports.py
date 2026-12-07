#!/usr/bin/env python3
"""Build Assure Part I from saved aggregates only; never read survey records."""

from html import escape
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from evs_assure.protocol import sha256

ROOT = Path(__file__).resolve().parents[1]
NAVY, TEAL = '#15324A', '#168C8C'
STATUS = {'green':'#1D7544','amber':'#A66600','red':'#B5373A'}
BODY = ParagraphStyle('body',fontName='Helvetica',fontSize=9.0,leading=12.0,spaceAfter=6,textColor=colors.HexColor('#23313B'))
SMALL = ParagraphStyle('small',parent=BODY,fontSize=7.7,leading=10.0,spaceAfter=5)
HEADING = ParagraphStyle('heading',parent=BODY,fontName='Helvetica-Bold',fontSize=10.4,leading=13,spaceBefore=7,spaceAfter=5,keepWithNext=True,textColor=colors.HexColor(NAVY))
CELL = ParagraphStyle('cell',parent=BODY,fontSize=7.4,leading=9.6,spaceAfter=0)
HEAD = ParagraphStyle('head',parent=CELL,fontName='Helvetica-Bold',textColor=colors.white)


def load(name):
    return json.loads((ROOT/'03_assure/results'/name).read_text())


def ci(item,decimals=3):
    return f"{item['estimate']:.{decimals}f} [{item['interval'][0]:.{decimals}f}, {item['interval'][1]:.{decimals}f}]"


def make_figure(subgroups,errors,overall):
    data=subgroups[(subgroups.model=='boosting')&(subgroups.field=='country')].sort_values('mae')
    fig,(left,right)=plt.subplots(1,2,figsize=(8,4.0),gridspec_kw={'width_ratios':[1.25,1]},layout='constrained')
    positions=np.arange(len(data))
    for pos,row in zip(positions,data.itertuples()):
        gap=row.mae-overall
        colour=STATUS['red'] if gap>.5 else (STATUS['amber'] if gap>.3 else TEAL)
        left.errorbar(row.mae,pos,xerr=[[row.mae-row.mae_low],[row.mae_high-row.mae]],fmt='o',ms=3,color=colour,capsize=2,lw=.8)
    left.axvline(overall,color=NAVY,ls='--',lw=1,label='Overall average')
    left.set_yticks(positions,data.value)
    left.set_xlabel('Prediction error (MAE)')
    left.set_title('Error by country',loc='left',fontsize=10,color=NAVY)
    left.legend(fontsize=7,loc='lower right')
    left.tick_params(labelsize=7)
    d=errors[errors.model=='boosting']
    right.bar(d.actual_score,d.mae,color=TEAL,width=.7)
    right.set_xticks(np.arange(1,11))
    right.set_xlabel('Actual life-satisfaction score')
    right.set_ylabel('Prediction error (MAE)')
    right.set_title('Error by reported satisfaction',loc='left',fontsize=10,color=NAVY)
    right.tick_params(labelsize=8)
    for ax in (left,right):
        ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='x' if ax is left else 'y',alpha=.15)
    folder=ROOT/'03_assure/figures';folder.mkdir(exist_ok=True)
    path=folder/'part1_error_distribution.png'
    fig.savefig(path,dpi=180);plt.close(fig)
    return path


def build():
    r=load('backtest.json')
    if sha256(ROOT/'03_assure/protocol/part1_plan.json')!=r['identity']['protocol_sha256']:
        raise ValueError('Saved evaluation and current protocol differ.')
    subgroups=pd.read_csv(ROOT/'03_assure/results/subgroups.csv')
    errors=pd.read_csv(ROOT/'03_assure/results/errors_by_actual_score.csv')
    primary=r['partitions']['same_country_test'];transfer=r['partitions']['country_test']
    boost=primary['boosting'];register={t['id']:t for t in r['register']}
    picture=make_figure(subgroups,errors,boost['mae']['estimate'])
    width=A4[0]-72
    story=[];md=['# Model Assurance Report - Part I: Backtesting\n']
    def heading(text):
        story.append(Paragraph(text,HEADING));md.append('\n## '+text)
    def paragraph(text,small=False):
        story.append(Paragraph(text,SMALL if small else BODY));md.append(text)
    def table(headers,rows,widths):
        cells=[[Paragraph(str(v),HEAD) for v in headers]]
        cells += [[Paragraph(str(v),CELL) for v in row] for row in rows]
        item=Table(cells,colWidths=[width*x for x in widths],repeatRows=1,hAlign='LEFT')
        item.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor(NAVY)),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F0F6F7'),colors.white]),
            ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),4),
            ('BOTTOMPADDING',(0,0),(-1,-1),4),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6)]))
        story.extend([item,Spacer(1,5)])
        md.extend(['| '+' | '.join(headers)+' |','|'+'---|'*len(headers)])
        md.extend('| '+' | '.join(str(v) for v in row)+' |' for row in rows)
    heading('1. What was tested')
    paragraph('Four models from Develop were tested without retraining: histogram gradient boosting (champion), random forest, ordinal logistic regression and a baseline using the training median. They predict life satisfaction A170 (1-10) for EVS-style respondents. The plan and test limits were fixed before evaluation. The original split was kept: <b>10,079 new respondents in 30 known countries</b>, plus <b>9,296 respondents in six unseen countries</b>.')
    paragraph('MAE is the average absolute error of the median prediction, in satisfaction points; lower is better. All models were tested on the same people, with equal weight. We used 2,000 paired bootstrap samples within countries (1,000 for group intervals). The 95% intervals are approximate: missing survey-design information may make them too narrow. Holm correction covers both model comparisons and the mean-calibration check. Group bias is the average true score minus the expected score.',True)
    heading('2. Main results')
    labels={'baseline':'Baseline','ordinal':'Ordinal','forest':'Random forest','boosting':'Boosting'}
    rows=[]
    for name in ['baseline','ordinal','forest','boosting']:
        rows.append([labels[name],f"{r['training_scores'][name]['mae']:.3f}",f"{r['cv_scores'][name]['mae']:.3f}",ci(primary[name]['mae']),f"{primary[name]['log_loss']['estimate']:.3f}",f"{primary[name]['rps']['estimate']:.4f}"])
    table(['Model','Train MAE','CV MAE','Test MAE [95% interval]','Log loss','RPS'],rows,[.16,.11,.11,.34,.14,.14])
    paragraph(f"Boosting reduces MAE by <b>{100*boost['skill']['estimate']:.2f}%</b> compared with the baseline. Its test error is close to cross-validation; earlier production-validation MAE was {r['production_validation']['scores']['mae']:.3f}. Log loss and RPS also favour boosting on this main test. Training used 34,740 people; earlier validation used 5,007.")
    forest=r['comparisons']['forest'];ordinal=r['comparisons']['ordinal']
    paragraph(f"Its MAE gain is {forest['gain']:.4f} over the forest [95%: {forest['interval'][0]:.4f}, {forest['interval'][1]:.4f}; adjusted p={forest['p_holm']:.4f}] and {ordinal['gain']:.4f} over ordinal regression [{ordinal['interval'][0]:.4f}, {ordinal['interval'][1]:.4f}; p={ordinal['p_holm']:.4f}]. Both differences are statistically clear but below our <b>0.05-point practical margin</b>. The intervals themselves are not adjusted for multiple comparisons.",True)
    heading('3. Test plan and decisions')
    specifications=[
        ('T01','Improvement over baseline','Pass >=20%; review 5 to <20%; fail <5%',f"{100*register['T01']['value']:.2f}%",'Useful baseline improvement.'),
        ('T02','Gain over forest','Pass >=+0.05; fail <=-0.05; both need p<0.05. Otherwise review.',f"{forest['gain']:.4f}",'Gain is small; keep alternatives.'),
        ('T03','Gain over ordinal','Same rule as T02.',f"{ordinal['gain']:.4f}",'Gain is small; keep alternatives.'),
        ('T04','CV-to-test error increase','Pass <=10%; review >10 to 20%; fail >20%',f"{100*register['T04']['value']:.2f}%",'No large overall deterioration.'),
        ('T05','Largest group error gap','Pass <=0.30; review >0.30 to 0.50; fail >0.50',f"+{register['T05']['value']:.3f}",'Restrict use in weak groups.'),
        ('T06','Largest absolute group bias','Pass <=0.25; review >0.25 to 0.50; fail >0.50',f"{register['T06']['value']:.3f}",'Small bias; calibration still needs work.'),
        ('T07','Wrong-way response','Pass <=5%; review >5 to 15%; fail >15%',f"{100*register['T07']['value']:.2f}%",'Close to the limit; check in Part III.'),
        ('T08','New-country error increase','Same percentage limits as T04.',f"{100*register['T08']['value']:.2f}%",'Keep the current country limits.'),
    ]
    names={'green':'PASS','amber':'REVIEW','red':'FAIL'}
    rows=[]
    for ident,title,limits,value,action in specifications:
        status=register[ident]['status']
        rows.append([ident+' '+title,limits,f"<font color='{STATUS[status]}'><b>{names[status]}</b></font><br/>{value}",action])
    table(['Check','Limits fixed before testing','Result','Action'],rows,[.25,.32,.14,.29])
    paragraph('The limits are project choices. A 0.05 MAE gain means five fewer absolute-error points per 100 people. Group checks require at least 100 cases. Exact rules and supporting results are in the repository.',True)
    story.append(PageBreak());md.append('\n---\n')
    heading('4. Where the model struggles')
    story.append(Image(str(picture),width=width,height=width*4.0/8))
    md.append('![Prediction errors by country and reported satisfaction](../figures/part1_error_distribution.png)')
    paragraph('Left: country errors with pointwise 95% intervals; red and amber follow the group-error limits. Right: errors for each reported satisfaction score. The dashed line is the overall MAE.',True)
    paragraph('<b>Georgia (GE) and Albania (AL) are the weakest countries:</b> MAE 2.159 (440 people) and 1.856 (292 people). Low satisfaction is also difficult: for people who answered 1, MAE is 4.760 (204 people). These groups explain why a good overall average is not enough.')
    heading('5. Further checks')
    mz=r['mz']
    paragraph(f"<b>Calibration:</b> the Mincer-Zarnowitz check gives intercept {mz['intercept']:.3f}, slope {mz['slope']:.3f} and adjusted p={mz['p_holm']:.4f}, using 30-country robust errors. Mean predictions are not perfectly calibrated. This uses expected numeric scores; the main MAE still uses the distribution median. The numeric-scale assumption is an extra simplification.",True)
    d=r['direction']
    paragraph(f"<b>Direction:</b> increasing perceived control by one point lowered the expected prediction by more than 0.05 in {100*d['wrong_way_fraction']:.2f}% of {d['n']:,} profiles [95%: {100*d['interval'][0]:.2f}-{100*d['interval'][1]:.2f}%]. This passes narrowly; the interval crosses the 5% limit. It checks model behaviour, not a causal effect.",True)
    paragraph(f"<b>Unseen countries:</b> boosting MAE is {ci(transfer['boosting']['mae'])}. The forest is slightly better on MAE ({transfer['forest']['mae']['estimate']:.3f}), while boosting has better probability scores. The different country mix can explain the lower error. These six countries do not prove generalisation to other countries or later years. The public predictor still rejects unsupported countries.",True)
    heading('6. Population estimates and causality')
    overall={x['value']:x for x in r['inference_reference']['overall']}
    contrasts={x['contrast']:x for x in r['inference_reference']['contrasts']}
    inc=contrasts['income_high_minus_low'];emp=contrasts['paid_minus_unemployed']
    paragraph(f"Existing training-only weighted estimates remain: high satisfaction (scores 7-10) {100*overall['equal_country']['estimate']:.2f}% [95%: {100*overall['equal_country']['ci_low']:.2f}-{100*overall['equal_country']['ci_high']:.2f}%]; high- versus low-income gap {100*inc['estimate']:.2f} percentage points [{100*inc['ci_low']:.2f}-{100*inc['ci_high']:.2f}]; paid-work versus unemployment gap {100*emp['estimate']:.2f} [{100*emp['ci_low']:.2f}-{100*emp['ci_high']:.2f}]. These approximate intervals do not remove missing-data or measurement bias. Different pooling weights answer different population questions, so MAE cannot rank them.",True)
    placebo=r['inference_placebo']
    paragraph(f"A training-only random-label check produced a near-zero weighted gap ({100*placebo['mean_gap']:+.3f} percentage points). It checks the calculation, not hidden confounding.",True)
    paragraph('The causal effect of getting a job, its interval and a hidden-confounding robustness value remain unavailable. A future study could randomise job-programme offers, follow initially unemployed adults aged 18-64 for 12 months and pre-specify A170 as the primary outcome, without peeking. This would identify the effect of the offer; the employment effect needs further assumptions.',True)
    heading('7. Conclusion')
    paragraph('<b>Keep boosting as a research reference with limits.</b> It clearly beats the baseline, but its advantage over simpler models is small. Do not approve unrestricted use, especially in Georgia and Albania. Any model change needs fresh independent validation. Probability uncertainty and stress checks follow in Parts II and III.')
    paragraph('Code, complete test rules and reproduction steps: README.md and 03_assure/README.md. Source: EVS/WVS (2024), ZA7505 v5.0.0, doi:10.4232/1.14320.',True)
    def decorate(canvas,doc):
        w,h=A4;canvas.saveState()
        canvas.setFillColor(colors.HexColor(NAVY));canvas.rect(36,h-83,w-72,51,fill=True,stroke=False)
        canvas.setFillColor(colors.white);canvas.setFont('Helvetica-Bold',13)
        canvas.drawString(47,h-51,'Model Assurance Report - Part I')
        canvas.setFont('Helvetica',9);canvas.drawString(47,h-66,'Backtesting | EVS life satisfaction')
        canvas.setFillColor(colors.HexColor(TEAL));canvas.rect(36,h-86,w-72,3,fill=True,stroke=False)
        canvas.setFillColor(colors.HexColor('#60717C'));canvas.setFont('Helvetica',6.5)
        canvas.drawString(36,25,'Filip Karika | 4EK481 / 4EK666 | Winter semester 2026 | EVS 2017-2021')
        canvas.drawRightString(w-36,25,f'Page {doc.page}');canvas.restoreState()
    output=ROOT/'03_assure/output/filip_karika_model_assurance_report_part_1.pdf'
    output.parent.mkdir(exist_ok=True)
    doc=SimpleDocTemplate(str(output),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=100,bottomMargin=40,
                          title='Model Assurance Part I: Backtesting',author='Filip Karika')
    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
    pages=len(PdfReader(output).pages)
    if pages!=2:
        raise RuntimeError(f'Expected two pages, got {pages}; repair layout.')
    source=ROOT/'03_assure/report/model_assurance_report_part_1.md'
    source.parent.mkdir(exist_ok=True)
    source.write_text('\n\n'.join(md)+'\n')
    print(f'Created {output} ({pages} pages)')


if __name__=='__main__':
    build()

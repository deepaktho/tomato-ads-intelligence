"""Generate the two-page Tomato Ads CFO memo (Python 3.10+, ReportLab).

Run: python reports/generate_executive_memo.py
Optional: python reports/generate_executive_memo.py --output reports/custom.pdf

This is a reproducible presentation of the established analysis snapshot,
not a new estimation pipeline. Numeric inputs below come from the project's
reported SQL, difference-in-differences and root-cause analysis outputs.
Update the snapshot and corresponding supporting text if the analysis changes.
"""
from argparse import ArgumentParser
from pathlib import Path
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfgen import canvas

# Snapshot of established project results, in INR unless noted.
S = dict(
    restaurants=1080, advertisers=411, orders=766975,
    gmv=440228493, spend=7770833.48, attributed_gmv=24197007,
    attributed_orders=42014,
    matched_spend=1904663.64, matched_attributed_gmv=5659286,
    incremental_gmv=922347.8, gmv_ci=(-607106.1177, 2451801.7177),
    incremental_orders=1891.4, orders_ci=(-264.2168, 4047.0168),
    order_lift=1.8153, gmv_p=.2018, orders_p=.0777,
    trend_adjusted_gmv_per_city_week=8467.7664,
    week20_gmv=1895020, week21_gmv=1498844,
    traffic=-27176.3446, conversion=-335506.9090, aov=-33492.7464,
    attempts_affected=940, failures_affected=606, baseline_failure_pct=1.506456,
    lost_orders=569.855477, lost_gmv=316882.032208,
    loss_sensitivity=(305040.223772, 329601.230821),
)
W,H=A4
M=42
CW=W-2*M
INK=HexColor("#152538")
MUTED=HexColor("#4F6372")
RED=HexColor("#A93832")
TEAL=HexColor("#087F79")
PALE=HexColor("#EAF6F3")
ROSE=HexColor("#FBEFED")
GRAY=HexColor("#EEF2F5")
LINE=HexColor("#CBD5DB")

def rr(c,x,t,w,h,fill, radius=7):
    c.setFillColor(fill)
    c.roundRect(x,H-t-h,w,h,radius,stroke=0,fill=1)

def txt(c,x,t,s,size=10,color=INK,bold=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    c.setFillColor(color)
    c.drawString(x,H-t-size,s)

def right(c,x,t,s,size=10,color=INK,bold=False):
    c.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    c.setFillColor(color)
    c.drawRightString(x,H-t-size,s)

def para(c,x,t,w,s,size=10.4,leading=14.2,color=INK,limit=None):
    style=ParagraphStyle("memo",fontName="Helvetica",fontSize=size,
                         leading=leading,textColor=color,spaceAfter=0)
    p=Paragraph(s,style)
    _,h=p.wrap(w,H)
    if limit is not None and h > limit + .01:
        raise ValueError(f"Text overflow ({h:.1f} > {limit}): {s[:60]}")
    p.drawOn(c,x,H-t-h)
    return t+h

def rule(c,t):
    c.setStrokeColor(LINE)
    c.setLineWidth(.7)
    c.line(M,H-t,W-M,H-t)

def section(c,t,s):
    txt(c,M,t,s,13,INK,True)

def header(c,n,topic,headline,sub):
    c.setFillColor(INK); c.rect(0,H-9,W,9,stroke=0,fill=1)
    txt(c,M,25,"TOMATO  /  BOOST ADS",10,TEAL,True)
    right(c,W-M,25,"INDIA AI OPEN  |  M7",9,MUTED,True)
    txt(c,M,46,topic.upper(),9,MUTED,True)
    para(c,M,62,CW,headline,23,26,INK,52)
    para(c,M,121,CW,sub,10,13,MUTED,26)
    rule(c,151)
    rule(c,802)
    txt(c,M,810,"Deepak Thorat  |  Executive readout  |  Apr-Oct 2026 dataset",8,MUTED)
    right(c,W-M,810,f"{n} / 2",8,MUTED,True)

def metric(c,x,t,w,h,value,label,detail,fill,color):
    rr(c,x,t,w,h,fill)
    txt(c,x+13,t+8,label,9,MUTED,True)
    txt(c,x+13,t+23,value,26,color,True)
    para(c,x+13,t+58,w-26,detail,9,12,MUTED,h-64)

def chart_ci(c,t,est,lo,hi,attrib):
    # Common linear scale shows the same-period comparison and uncertainty.
    x0=M+12; x1=W-M-12
    a,b=-.5,3.2
    X=lambda z:x0+(z-a)/(b-a)*(x1-x0)
    yy=H-(t+30)
    c.setStrokeColor(LINE); c.setLineWidth(1)
    c.line(x0,yy,x1,yy)
    for v in (0,1,2,3):
        x=X(v); c.line(x,yy-4,x,yy+4)
        c.setFont("Helvetica",8); c.setFillColor(MUTED)
        c.drawCentredString(x,yy-16,f"{v}x")
    c.setStrokeColor(TEAL); c.setLineWidth(3)
    c.line(X(lo),yy,X(hi),yy)
    for v in (lo,hi): c.line(X(v),yy-5,X(v),yy+5)
    c.setFillColor(TEAL); c.circle(X(est),yy,5,stroke=0,fill=1)
    c.setFillColor(RED); c.circle(X(attrib),yy,5,stroke=0,fill=1)
    txt(c,X(lo),t+6,f"{lo:.2f}x",8,TEAL)
    right(c,X(hi)+14,t+6,f"{hi:.2f}x",8,TEAL)
    right(c,X(attrib)+5,t+6,f"{attrib:.2f}x attributed",9,RED,True)
    para(c,M+12,t+49,CW-24,"Teal: incremental ROAS (95% CI: -0.32x to 1.29x); red: attributed ROAS.",8.6,11,MUTED,13)

def page1(c):
    attributed=S["matched_attributed_gmv"]/S["matched_spend"]
    inc=S["incremental_gmv"]/S["matched_spend"]
    lo,hi=[v/S["matched_spend"] for v in S["gmv_ci"]]
    header(c,1,"CFO memo  /  Commercial effectiveness",
           "Boost credits 3x ad spend in GMV,<br/>but incremental sales remain uncertain",
           "Decision request: keep Boost available, pause broad CPC increases and expansion, and fund a controlled incrementality test.")
    para(c,M,163,CW,
         "<b>Six-month context.</b> INR 44.02 crore delivered GMV; 411 of 1,080 restaurants advertised (38.1%). "
         "INR 77.71 lakh eligible spend was credited with INR 2.42 crore GMV and 42,014 orders "
         "(3.11x 24-hour last-click ROAS). This is attribution, not proof of incremental sales.",10.4,14.2,INK,57)
    section(c,236,"01  |  What did Boost actually add?")
    txt(c,M,257,"Comparable period: early-launch cities, 1 Jun-26 Jul 2026",9.3,MUTED)
    gap=10; w=(CW-gap)/2
    metric(c,M,274,w,90,f"{attributed:.2f}x","ATTRIBUTED ROAS",
           "INR 56.59 lakh credited GMV on INR 19.05 lakh eligible spend.",ROSE,RED)
    metric(c,M+w+gap,274,w,90,f"{inc:.2f}x","INCREMENTAL ROAS",
           "INR 9.22 lakh estimated added GMV on the same eligible spend.",PALE,TEAL)
    chart_ci(c,372,inc,lo,hi,attributed)
    para(c,M,438,CW,
         "<b>Estimated 1,891 additional delivered orders (+1.82%)</b>; 95% CI: -264 to 4,047 "
         "(p=0.078). Additional GMV: INR 9.22 lakh; 95% CI: -6.07 to 24.52 lakh (p=0.202). "
         "Neither effect is statistically significant at 5%. The point estimate is about 16% of attributed GMV; "
         "the rest cannot be classified as proven cannibalization.",10.2,14,INK,70)
    rule(c,520)
    section(c,532,"02  |  Why the estimate is informative, not definitive")
    para(c,M,553,CW,
         "<b>Design:</b> city-level intent-to-treat difference-in-differences. Bengaluru, Chennai, Hyderabad and Pune "
         "launched 1 Jun; five later cities acted as not-yet-treated controls until 27 Jul. Weeks 1-16: "
         "144 city-weeks, 32 treated post-launch; city and week fixed effects, city-clustered standard errors.",10.2,14,INK,70)
    para(c,M,620,CW,
         "<b>Checks:</b> no detected differential pre-trends (orders p=0.789; GMV p=0.356) or placebo effect "
         "(p=0.723 / 0.519); leave-one-city-out estimates remain positive. Assignment-permutation diagnostics "
         "(p=0.095 / 0.254) are also inconclusive. Trend adjustment reduces iROAS to ~0.14x.",10.2,14,INK,70)
    rr(c,M,691,CW,84,GRAY)
    para(c,M+12,701,CW-24,
         "<b>Limits and CFO implication:</b> only nine cities; limited power and non-random launch/ad adoption; "
         "pre-trend tests cannot prove parallel trends. No untreated cities after week 16, so do not extrapolate "
         "the estimate to the full six months or individual restaurants. GMV is not restaurant profit; the point "
         "iROAS is below 1x even before margins. Do not price off last-click ROAS alone.",10,13.5,INK,70)
    c.showPage()

def page2(c):
    loss=S["week20_gmv"]-S["week21_gmv"]
    assert abs(S["traffic"]+S["conversion"]+S["aov"]+loss)<.01
    header(c,2,"CFO memo  /  Operational risk and actions",
           "Kolkata's week-21 dip points to<br/>a payment regression",
           "24-30 Aug 2026: Kolkata GMV fell 20.91% week on week, despite nationwide GMV rising 0.67%.")
    gap=10; w=(CW-gap)/2
    metric(c,M,163,w,89,"-20.91%","OBSERVED KOLKATA GMV",
           "INR 18.95L to 14.99L; decline INR 3.96 lakh.",ROSE,RED)
    metric(c,M+w+gap,163,w,89,"INR 3.17L","ESTIMATED INCIDENT LOSS",
           "About 570 lost delivered orders; ~80% of observed decline.",PALE,TEAL)
    section(c,264,"03  |  GMV bridge: conversion explains most of the loss")
    # Proportional horizontal bars with direct INR and contribution labels.
    for i,(label,val) in enumerate([("Traffic",S["traffic"]),("Conversion",S["conversion"]),("Average order value",S["aov"])]):
        t=288+i*24
        txt(c,M,t,label,9.5,INK,True)
        bx=M+129; bw=191
        rr(c,bx,t+2,bw,10,GRAY,3)
        rr(c,bx,t+2,bw*abs(val)/loss,10,RED if i==1 else HexColor("#B8C6CB"),3)
        right(c,W-M,t,f"-INR {abs(val)/1000:,.1f}k   |   {abs(val)/loss:.1%}",9.3,INK,True)
    para(c,M,362,CW,
         "GMV = sessions x delivered orders/session x GMV/delivered order. Sequential bridge reconciles to "
         "-INR 396,176. Sessions fell 1.43%; delivery conversion fell from 17.01% to 13.95%; AOV fell 2.19%.",9.5,13,MUTED,42)
    section(c,408,"04  |  Incident signature and impact sizing")
    para(c,M,429,CW,
         "<b>Kolkata Android 7.4.0, UPI, 24-29 Aug:</b> 606 of 940 attempts failed (64.47%) vs 1.51% "
         "historical pooled baseline (weeks 18-20). Other Android versions, UPI, week 21: 1.54%. "
         "The observed 7.4.1 UPI failure rate recovered to 1.92% on 30 Aug.",10.2,14,INK,56)
    para(c,M,490,CW,
         "Counterfactual estimate: apply historical failure rate, delivery success conditional on no payment failure "
         "and AOV to affected attempts. Estimated loss INR 3.17 lakh; alternative baselines: INR 3.05-3.30 lakh "
         "(sensitivity range, not a confidence interval). Strong association, not proof of a software defect: "
         "confirm with release/payment logs; retries and substitution may affect the estimate. Do not add this "
         "loss to the GMV bridge.",10.1,13.7,INK,83)
    rule(c,579)
    section(c,590,"05  |  Recommended next steps")
    actions=[
        ("NOW  /  Engineering","Investigate UPI error logs; gate Android releases with a canary and city/version/payment failure alerts. Route affected users to recovery or alternative payment flows."),
        ("NEXT  /  Ads & Finance","Test lower CPC/bid caps and new or lapsed customer targeting in randomized arms with holdouts. Measure incremental orders, GMV, contribution after ad cost and repeat behavior."),
        ("SCALE  /  Leadership","Expand only if incremental contribution clears ad cost with credible uncertainty. Report attributed and incremental ROAS separately; avoid restaurant-level causal claims.")
    ]
    for i,(label,body) in enumerate(actions):
        t=613+i*51
        rr(c,M,t,CW,46,GRAY)
        txt(c,M+10,t+6,label,8.8,TEAL,True)
        para(c,M+131,t+5,CW-141,body,9.1,11.5,INK,35)
    para(c,M,770,CW,
         "Evidence: project metric definitions, attribution model, city-week DiD and week-21 RCA outputs. "
         "All amounts INR; eligible clicks/impressions restricted to campaign dates; sensitivity is observational.",8.3,10.2,MUTED,24)
    c.showPage()

def generate(output):
    output=Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas(str(output),pagesize=A4,pageCompression=1,invariant=1)
    c.setTitle("Tomato Boost Ads | Executive CFO memo")
    c.setAuthor("Deepak Thorat")
    c.setSubject("India AI Open - Data Analyst (Gen AI) - M7")
    page1(c); page2(c)
    c.save()
    return output

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,
                        default=Path(__file__).resolve().parent/"tomato_ads_executive_memo.pdf")
    args=parser.parse_args()
    print(f"Created: {generate(args.output)}")

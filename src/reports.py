"""Generate portable historical allocation reports in memory."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Table,TableStyle,Paragraph,Spacer


def portfolio_pdf(report):
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=58,bottomMargin=50,
                          title="RippleRisk AI | Portfolio comparison",author="RippleRisk AI")
    theme=getSampleStyleSheet()
    navy=colors.HexColor("#10283E")
    green=colors.HexColor("#006757")
    title=ParagraphStyle("head",parent=theme["Title"],fontSize=23,leading=28,alignment=0,textColor=navy)
    body=ParagraphStyle("body",parent=theme["BodyText"],fontSize=10,leading=15,textColor=navy)
    sub=ParagraphStyle("section",parent=theme["Heading2"],textColor=green,spaceBefore=16)
    def draw(canvas,doc):
        canvas.setFillColor(green)
        canvas.setFont("Helvetica-Bold",10)
        canvas.drawString(42,807,"RippleRisk AI    /    PORTFOLIO RESEARCH")
        canvas.setFont("Helvetica",9)
        canvas.drawString(42,25,"Historical experiment only. No investment recommendation.")
        canvas.drawRightString(551,25,f"{doc.page}")
    def table(rows,widths):
        t=Table(rows,colWidths=widths,repeatRows=1,hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),navy),("TEXTCOLOR",(0,0),(-1,0),colors.white),
             ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("ALIGN",(1,0),(-1,-1),"RIGHT"),
             ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#EDF5F4"),colors.white]),
             ("FONTSIZE",(0,0),(-1,-1),9),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
        return t
    c=report["comparison"]
    labels={"entered":"Entered","equal":"Equal weight","min_variance":"Minimum variance"}
    rows=[["Portfolio","Return","Volatility","Max drawdown","Worst day"]]
    for k,label in labels.items():
        perf=c[k]["evaluation"]
        rows.append([label]+[f"{perf[n]:.2%}" for n in ("total_return","annual_volatility","max_drawdown","worst_day")])
    allocations=[["Holding","Entered","Equal weight","Minimum variance"]]
    allocations.extend([[symbol]+[f"{c[k]['weights'][symbol]:.2%}" for k in labels] for symbol in c["entered"]["weights"]])
    story=[Paragraph("How the allocations performed in 2025",title),
        Paragraph("This comparison uses the same stocks in three portfolios. The minimum-variance allocation used 2019-2024 daily returns and a shrinkage covariance estimate. Each portfolio held its starting shares through 2025.",body),
        Spacer(1,14),table(rows,[125,86,90,114,96]),Spacer(1,12),
        Paragraph(f"The optimization capped individual weights at {report['cap']:.0%}. Moving from the entered weights to the fitted weights would reallocate {report['turnover']:.1%} of capital. Volatility is annualized using 252 sessions.",body),
        Paragraph("How to interpret the results",sub),
        Paragraph("Drawdown measures the decline from a running peak. The stock sample favours companies with complete histories. The comparison excludes taxes, fees and trading constraints. Historical outcomes do not establish future returns.",body),
        Paragraph("Source: Yahoo Finance adjusted closes from the 2019-2025 study.",body),
        Paragraph("Starting weights",sub),table(allocations,[155,108,108,140])]
    doc.build(story,onFirstPage=draw,onLaterPages=draw)
    return buffer.getvalue()


"""Build the plain-language learning handbook from its editable Markdown."""
from pathlib import Path
import re
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Preformatted, Flowable
from reportlab.lib.pagesizes import A4

ROOT=Path(__file__).resolve().parents[1]
NAVY=colors.HexColor('#102B40');TEAL=colors.HexColor('#006F63');GREY=colors.HexColor('#445A6E')


class ProjectFlow(Flowable):
    def __init__(self):super().__init__();self.width=490;self.height=205
    def draw(self):
        c=self.canv;c.setFont('Helvetica-Bold',10)
        for x,title,rows in [(0,'Market / research',['Exchange records','Match securities and dates','Calculate / test models','Results with limits']),
                             (254,'Documents / RAG',['Company filings','Text extraction / OCR review','Retrieve relevant passages','Source-based explanation'])]:
            c.setFillColor(TEAL);c.drawString(x,190,title)
            for i,label in enumerate(rows):
                y=150-i*41;c.setFillColor(colors.HexColor('#E5F1EF'));c.setStrokeColor(TEAL)
                c.roundRect(x,y,230,30,5,fill=1,stroke=0)
                c.setFillColor(NAVY);c.setFont('Helvetica',10);c.drawCentredString(x+115,y+10,label)
                if i<3:
                    c.setStrokeColor(TEAL);c.line(x+115,y-2,x+115,y-9)
                    p=c.beginPath();p.moveTo(x+112,y-7);p.lineTo(x+115,y-11);p.lineTo(x+118,y-7);c.drawPath(p,stroke=1)


def build():
    target=ROOT/'output/pdf/RippleRisk-Beginners-Guide.pdf';target.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle('GuideTitle',fontName='Helvetica-Bold',fontSize=26,leading=31,textColor=NAVY,spaceAfter=18))
    styles.add(ParagraphStyle('GuideSection',fontName='Helvetica-Bold',fontSize=19,leading=24,textColor=NAVY,spaceBefore=8,spaceAfter=14,keepWithNext=True))
    styles.add(ParagraphStyle('GuideSub',fontName='Helvetica-Bold',fontSize=12.5,leading=17,textColor=TEAL,spaceBefore=12,spaceAfter=7,keepWithNext=True))
    styles.add(ParagraphStyle('GuideBody',fontName='Helvetica',fontSize=10.7,leading=15.2,textColor=GREY,spaceAfter=9))
    styles.add(ParagraphStyle('GuideCell',parent=styles['GuideBody'],fontSize=9.4,leading=12.6,spaceAfter=0))
    styles.add(ParagraphStyle('GuideCode',fontName='Courier',fontSize=8.4,leading=12,textColor=NAVY,backColor=colors.HexColor('#F1F5F7'),borderPadding=9,spaceBefore=4,spaceAfter=12))
    def inline(text):
        text=escape(text.replace('→',' -> ').replace('×',' x '))
        text=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',text)
        return re.sub(r'`([^`]+)`',r'<font name="Courier" size="9">\1</font>',text)
    def para(text,style='GuideBody',bullet=None):return Paragraph(inline(text),styles[style],bulletText=bullet)
    lines=(ROOT/'documentation/RippleRisk-Beginners-Guide.md').read_text(encoding='utf-8').splitlines()
    story=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line=='<!-- pagebreak -->':story.append(PageBreak());i+=1;continue
        if line==':::flow':story.append(ProjectFlow());i+=1;continue
        if line.startswith('```'):
            code=[];i+=1
            while i<len(lines)and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            story.append(Preformatted('\n'.join(code),styles['GuideCode']));i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines)and lines[i].strip().startswith('|'):
                cells=[x.strip()for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[-: ]+',x)for x in cells):rows.append([para(x,'GuideCell')for x in cells])
                i+=1
            table=Table(rows,colWidths=[132,358],repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#D7EBE6')),('TEXTCOLOR',(0,0),(-1,-1),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#F4F7F9'),colors.white]),('LINEBELOW',(0,0),(-1,0),.6,TEAL)]))
            story.extend([table,Spacer(1,12)]);continue
        if line.startswith('# '):story.append(para(line[2:],'GuideTitle'));i+=1;continue
        if line.startswith('## '):story.append(para(line[3:],'GuideSection'if re.match(r'\d+\.',line[3:])else'GuideSub'));i+=1;continue
        match=re.match(r'^(?:- |(\d+)\. )(.+)',line)
        if match:
            story.append(para(match[2],bullet=(match[1]+'.')if match[1]else'•'));i+=1;continue
        parts=[line];i+=1
        while i<len(lines)and lines[i].strip()and not re.match(r'^(#|\||```|<!--|:::|- |\d+\. )',lines[i].strip()):parts.append(lines[i].strip());i+=1
        story.append(para(' '.join(parts)))
    def footer(canvas,doc):
        canvas.setTitle('RippleRisk AI — Beginner Handbook');canvas.setAuthor('RippleRisk AI')
        canvas.setStrokeColor(colors.HexColor('#D7E1E8'));canvas.line(50,43,545,43)
        canvas.setFont('Helvetica',8);canvas.setFillColor(GREY)
        canvas.drawString(50,28,'RippleRisk AI | Beginner handbook | 31 December 2026')
        canvas.drawRightString(545,28,str(doc.page))
    document=SimpleDocTemplate(str(target),pagesize=A4,rightMargin=52,leftMargin=52,topMargin=48,bottomMargin=58)
    document.build(story,onFirstPage=footer,onLaterPages=footer)
    print(target)


if __name__=='__main__':build()

"""Real OCR check using a generated scan, never a fabricated market filing."""
import io,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from src.filing_ingestion import extract_pdf
from src.recall_fields import component_manufacturers
image=Image.new('RGB',(1500,600),'white');draw=ImageDraw.Draw(image)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',42)
for i,line in enumerate(['Component Manufacturer','Name: Example Parts Ltd','Address: 1 Example Road']):draw.text((60,70+i*100),line,font=font,fill='black')
buffer=io.BytesIO();pdf=Canvas(buffer,pagesize=(750,300));pdf.drawImage(ImageReader(image),0,0,width=750,height=300);pdf.save()
result=extract_pdf(buffer.getvalue(),ocr=True)
found=component_manufacturers(result['pages'])
passed=any(name=='Example Parts Ltd' for _,name in found)
report={'fixture':'Generated image-only PDF, not an actual filing','status':result['status'],'found':found,'passed':passed,'review_required':result['review_required']}
(ROOT/'documentation/ocr-check.json').write_text(json.dumps(report,indent=2));print(report)
if not passed:raise SystemExit(1)

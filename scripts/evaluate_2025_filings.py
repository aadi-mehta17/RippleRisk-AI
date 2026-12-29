"""Transfer check on four 2025 Part 573 reports, including a missing-name control.

Labels were fixed from the primary-source manufacturer field before running the
existing parser. Preserve the pre-fix run separately from later regression runs.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen
from unittest.mock import patch

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.recall_fields import component_manufacturers
from src.private_providers import ModelQuery, model_answer

CASES = [
    {"id":"25V645", "file":"RCLRPT-25V645-1129.pdf", "expected":"Robert Bosch Ltd", "page":2, "format":"new supplier metadata fields"},
    {"id":"25V712", "file":"RCLRPT-25V712-6928.pdf", "expected":"Robert Bosch GmbH", "page":2, "format":"new supplier metadata fields"},
    {"id":"25V091", "file":"RCLRPT-25V091-8569.PDF", "expected":"Magna International", "page":2, "format":"earlier template"},
    {"id":"25V193", "file":"RCLRPT-25V193-3458.PDF", "expected":None, "page":2, "format":"manufacturer field states NR"},
]


def evaluate(output, phase, *, ocr=False):
    cache=ROOT/'.local/2025-filings'
    cache.mkdir(parents=True,exist_ok=True)
    rows=[]
    for case in CASES:
        url='https://static.nhtsa.gov/odi/rcl/2025/'+case['file']
        target=cache/(case['id']+'.pdf')
        if not target.exists():
            with urlopen(Request(url,headers={'User-Agent':'RippleRisk public-document research'}),timeout=30) as response:
                payload=response.read()
            if not payload.startswith(b'%PDF'):
                raise ValueError('Source did not return a PDF')
            target.write_bytes(payload)
        payload=target.read_bytes()
        pages=[' '.join((page.extract_text() or '').split()) for page in PdfReader(io.BytesIO(payload)).pages]
        found=component_manufacturers(pages)
        expected=[] if case['expected'] is None else [(case['page'],case['expected'])]
        passages=[{'title':'NHTSA filing '+case['id'],'url':url+f'#page={case["page"]}','text':pages[case['page']-1]}]
        with patch('src.supplier_documents.search_pages',return_value=passages):
            answer=model_answer('structured-field-only',ModelQuery(question=f'What does filing {case["id"]} name in its component manufacturer field?',summary=''))
        row={**case,'source':url,'pdf_sha256':hashlib.sha256(payload).hexdigest(),
                     'found':found,'field_passed':found==expected,'answer':answer,
                     'citation_present':url in answer,
                     'answer_passed':(case['expected'] in answer and url in answer) if case['expected'] else ('do not contain a complete component-manufacturer field' in answer)}
        if ocr and case['id'] in {'25V712','25V193'}:
            import pypdfium2 as pdfium
            from reportlab.lib.utils import ImageReader
            from reportlab.pdfgen.canvas import Canvas
            from src.filing_ingestion import extract_pdf
            document=pdfium.PdfDocument(payload)
            page=document[case['page']-1]
            bitmap=page.render(scale=2)
            output_pdf=io.BytesIO()
            canvas=Canvas(output_pdf,pagesize=page.get_size())
            canvas.drawImage(ImageReader(bitmap.to_pil()),0,0,width=page.get_width(),height=page.get_height())
            canvas.save()
            bitmap.close();page.close();document.close()
            extracted=extract_pdf(output_pdf.getvalue(),ocr=True)
            ocr_found=component_manufacturers(extracted['pages'])
            ocr_expected=[] if case['expected'] is None else [(1,case['expected'])]
            row['ocr']={'method':'Rasterized official source page, not a naturally scanned filing',
                        'source_page':case['page'],'status':extracted['status'],
                        'review_required':extracted['review_required'],'found_in_derived_page':ocr_found,
                        'passed':ocr_found==ocr_expected and extracted['status']=='ocr_extracted'}
        rows.append(row)
    report={'phase':phase,'protocol':'Four primary-source labels fixed before the initial parser run. Convenience transfer sample, including one explicit missing-field control. Post-fix results are regression results, not independent validation.',
            'answer_evaluation':'Structured-field response supplied with the reviewed source page; not a retrieval or free-form LLM accuracy test',
            'parser_sha256':hashlib.sha256((ROOT/'src/recall_fields.py').read_bytes()).hexdigest(),
            'total':len(rows),'field_passed':sum(row['field_passed'] for row in rows),
            'answer_passed':sum(row['answer_passed'] for row in rows),'cases':rows}
    destination=ROOT/'documentation'/output
    if destination.exists() and phase=='pre_fix_transfer':
        raise FileExistsError('Preserve the original transfer record')
    destination.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='cases'}))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--ocr',action='store_true',help='Also check two rasterized official pages with optional OCR dependencies')
    args=parser.parse_args()
    evaluate('2025-filings-baseline.json' if args.baseline else '2025-filings-regression.json',
             'pre_fix_transfer' if args.baseline else 'post_fix_regression', ocr=args.ocr)

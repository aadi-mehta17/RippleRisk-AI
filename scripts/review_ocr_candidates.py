"""Produce a separate, source-bound OCR candidate; never edits the PDF/index."""
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.filing_ingestion import extract_pdf, searchable_pages
from src.ocr_review import reviewed_candidate


def review(pdf, output, reviews):
    output=Path(output)
    if output.exists():
        raise FileExistsError('Preserve earlier reviewed candidates; choose a new output')
    payload=Path(pdf).read_bytes()
    digest=hashlib.sha256(payload).hexdigest()
    records=[r for r in json.loads(Path(reviews).read_text(encoding='utf-8')) if r['pdf_sha256']==digest]
    if not records:
        raise ValueError('No source-bound line reviews match this PDF')
    raw=extract_pdf(payload,ocr=True)
    checked=reviewed_candidate(payload,raw,records)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({'pdf_sha256':digest,'raw_extraction':raw,
        'reviewed_candidate':checked,'native_searchable_pages':[page for page,_ in searchable_pages(checked)],
        'limits':'Supervised line repairs, not unseen recognizer accuracy. OCR pages remain quarantined; no index or financial feature was modified.'},indent=2),encoding='utf-8')
    print(json.dumps({'pdf_sha256':digest,'source_reviewed_line_corrections':len(records),
                      'review_required':checked['review_required'],'output':str(output)}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--reviews',type=Path,default=ROOT/'data/ocr_line_reviews.json')
    a=p.parse_args();review(a.pdf,a.output,a.reviews)

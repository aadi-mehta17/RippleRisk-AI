"""Original image-only pages, frozen labels and separately reported OCR cohorts."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import re
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.filing_ingestion import cached_pdf, extract_pdf
from src.ocr_models import verified_model, SHA256


def case_labels(case, text):
    expected = case.get('expected', [])
    if case.get('expected_blank') is True:
        if expected:
            raise ValueError('A blank-page control cannot also require text')
        return {'blank_source_has_no_recognized_text': not text.strip()}
    if not expected or any(not isinstance(label,str) or not label.strip() for label in expected):
        raise ValueError('Text recognition cases require nonempty frozen labels')
    return {label: label.lower().replace(',', '') in text for label in expected}


def evaluate(download=False, manifest_path=None, cache_directory=None, result_prefix='natural-scan-transfer', phase=None):
    from pypdf import PdfReader, PdfWriter
    if not re.fullmatch(r'[a-z0-9-]+', result_prefix):
        raise ValueError('Invalid result prefix')
    phase = phase or ('regression' if result_prefix == 'natural-scan-transfer' else 'first-pass')
    if phase not in {'regression', 'first-pass'}:
        raise ValueError('Invalid evaluation phase')
    manifest_path = manifest_path or ROOT/'checks/natural-scan-transfer.json'
    target = ROOT/'documentation'/f'{result_prefix}.json'
    if result_prefix != 'natural-scan-transfer' and target.exists():
        raise FileExistsError('Frozen first-pass result cannot be overwritten')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    for case in manifest['cases']:
        case_labels(case, '')  # Reject vacuous all([]) passes before running OCR.
    if not verified_model():
        raise ValueError('Run scripts/setup_ocr.py before comparing recognizers')
    results = []
    cache = cache_directory or ROOT/'.local/new-issuer-review'
    cache.mkdir(parents=True, exist_ok=True)
    for case in manifest['cases']:
        path = cache/(case['issuer']+'.pdf')
        if download:
            cached_pdf(case['url'], path)
        payload = path.read_bytes()
        if hashlib.sha256(payload).hexdigest() != case['sha256']:
            raise ValueError('Source PDF changed; freeze new labels rather than overwrite this check')
        writer = PdfWriter()
        writer.add_page(PdfReader(io.BytesIO(payload)).pages[case['page']-1])
        buffer = io.BytesIO();writer.write(buffer)
        page = buffer.getvalue()
        native = extract_pdf(page)
        if native['status'] != 'ocr_required':
            raise ValueError('Expected an original image-only page')
        backends = ['english'] if case['cohort']=='known regression' else ['bundled', 'english']
        for backend in backends:
            if backend == 'bundled':
                with patch('src.ocr_models.verified_model', return_value=None):
                    extracted = extract_pdf(page, ocr=True)
            else:
                extracted = extract_pdf(page, ocr=True)
            text = ' '.join(' '.join(extracted['pages']).lower().split()).replace(',', '')
            labels = case_labels(case, text)
            audit = extracted.get('ocr', {})
            results.append({'issuer': case['issuer'], 'source': case['url']+f"#page={case['page']}",
                            'page': case['page'], 'cohort': case['cohort'], 'backend': backend,
                            'status': extracted['status'], 'review_required': extracted['review_required'],
                            'label_checks': labels, 'passed': all(labels.values()),
                            'numeric_retries': [retry for p in audit.get('pages', []) for retry in p.get('numeric_retries', [])],
                            'spacing_retries': [retry for p in audit.get('pages', []) for retry in p.get('spacing_retries', [])],
                            'ambiguous_numeric_tokens': [token for p in audit.get('pages', [])
                                                         for token in p['ambiguous_numeric_tokens']]})
            (cache/f"{result_prefix}-{case['issuer']}-{case['page']}-{backend}-audit.json").write_text(json.dumps(extracted))
    report = {'protocol': manifest['label_policy'], 'recognizer_sha256': SHA256,
              'stage': 'Post-fix regression; original first-pass files preserved' if phase == 'regression' else 'Frozen first pass on the declared cohort; see protocol for prior issuer/page exposure',
              'protocol_sha256': hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
              'first_english_run': 'documentation/natural-scan-english-first-pass.json',
              'historical_baseline': 'documentation/natural-scan-baseline.json (0/2, preserved)',
              'cases': results, 'summary': {},
              'limits': 'Small convenience sample with cohorts declared in the frozen manifest. Recognition does not verify numbers, signs, columns or units. Literal phrase checks also expose spacing errors. No OCR output enters financial features automatically.'}
    for cohort in sorted({case['cohort'] for case in results}):
        for backend in ['bundled', 'english']:
            rows = [case for case in results if case['cohort']==cohort and case['backend']==backend]
            if rows:
                report['summary'][cohort+' / '+backend] = {'passed': sum(r['passed'] for r in rows), 'total': len(rows)}
    target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report['summary'], indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--cache-directory', type=Path)
    parser.add_argument('--result-prefix', default='natural-scan-transfer')
    parser.add_argument('--phase', choices=['first-pass','regression'])
    args = parser.parse_args()
    evaluate(args.download, args.manifest, args.cache_directory, args.result_prefix, args.phase)

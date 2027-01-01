"""Source-bound, human-reviewed disclosure cautions; never inferred from PDF text.

These are supervised evidence records, not a language-model accuracy claim.
Only the local reviewed registry can supply this metadata during indexing.
"""
import re


def review_metadata(source):
    review = source.get('disclosure_review')
    if not isinstance(review, dict):
        return {}
    if (not re.fullmatch(r'[a-f0-9]{64}', source.get('pdf_sha256', ''))
            or review.get('pdf_sha256') != source['pdf_sha256']):
        raise ValueError('Disclosure review must bind to the reviewed PDF hash')
    records = review.get('records')
    if not isinstance(records, list) or not records:
        raise ValueError('Disclosure review needs explicit evidence records')
    for row in records:
        if (not isinstance(row, dict) or row.get('topic') not in {'identifiers', 'manufacturing', 'registration', 'business'}
                or not isinstance(row.get('statement'), str) or not row['statement'].strip()
                or not isinstance(row.get('pages'), list) or not row['pages']
                or any(type(p) is not int or p < 1 for p in row['pages'])):
            raise ValueError('Malformed reviewed disclosure')
    return {'disclosure_review': review, 'source_pdf_sha256': source['pdf_sha256']}


def reviewed_answer(question, pages):
    if re.search(r'\b(future|predict|forecast|tomorrow|next\s+(?:year|month|week))\b', question, re.I):
        return None
    topic = ('identifiers' if re.search(r'\bISINs?\b', question, re.I) else
             'registration' if re.search(r'\b(RBI|CoR|certificate of registration)\b', question, re.I) else
             'manufacturing' if re.search(r'\b(manufactur\w*|factory|production|energy.conservation)\b', question, re.I) else
             'business' if re.search(r'\b(business|nature[ -]of[ -]industry)\b', question, re.I) else None)
    if topic is None:
        return None
    groups = {}
    for page in pages:
        if not any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', question, re.I)
                   for alias in page.get('issuer_aliases', []) if alias):
            continue
        review = page.get('disclosure_review')
        if not isinstance(review, dict) or review.get('pdf_sha256') != page.get('source_pdf_sha256'):
            continue
        if not re.fullmatch(r'[a-f0-9]{64}', review.get('pdf_sha256', '')):
            continue
        base = page['url'].split('#')[0]
        for row in review.get('records', []):
            if (isinstance(row, dict) and row.get('topic') == topic and isinstance(row.get('statement'), str)
                    and isinstance(row.get('pages'), list) and row['pages']
                    and all(type(p) is int and p > 0 for p in row['pages'])):
                groups[(base, row['statement'])] = row
    if len(groups) != 1:  # Cross-issuer/report ambiguity needs a separate review.
        return None
    (base, statement), row = next(iter(groups.items()))
    return ('Reviewed source disclosure: ' + statement + '\nSources: '
            + ' | '.join(base + '#page=' + str(p) for p in row['pages']))


def source_caution(pages):
    cautions = []
    for page in pages:
        review = page.get('disclosure_review', {})
        if (isinstance(review, dict) and re.fullmatch(r'[a-f0-9]{64}', review.get('pdf_sha256', ''))
                and review.get('pdf_sha256') == page.get('source_pdf_sha256')
                and isinstance(review.get('caution'), str) and review['caution'].strip()):
            value = review['caution'] + ' Source: ' + page['url'].split('#')[0]
            if value not in cautions:
                cautions.append(value)
    return '\n'.join('Source-quality caution: ' + value for value in cautions)

"""Source-bound corrections to OCR candidates, never automatic RAG admission."""
from copy import deepcopy
from datetime import datetime
import hashlib


def reviewed_candidate(payload, result, reviews):
    """Apply explicit source-checked line corrections to a copy of an extraction.

    Reviews bind the original PDF hash, page, original recognized line and its
    preceding context. Changed OCR/source or ambiguous occurrences fail closed.
    A correction is a supervised repair, not a new recognizer accuracy result.
    Unreviewed lines/pages remain quarantined by searchable_pages().
    """
    digest = hashlib.sha256(payload).hexdigest()
    output = deepcopy(result)
    applied = []
    for review in reviews:
        if review['pdf_sha256'] != digest:
            raise ValueError('OCR review belongs to a different PDF')
        known = datetime.fromisoformat(review['reviewed_at'].replace('Z', '+00:00'))
        if known.tzinfo is None or not review.get('reason') or not review['source'].startswith('https://'):
            raise ValueError('Dated primary-source review evidence is required')
        page = review['page']
        if not isinstance(page, int) or page < 1 or page > len(output.get('pages', [])):
            raise ValueError('Reviewed page is outside this extraction')
        audits = [row for row in output.get('ocr', {}).get('pages', []) if row['page'] == page]
        if len(audits) != 1:
            raise ValueError('Exact OCR page provenance is required')
        lines = audits[0]['accepted_lines']
        if not review['replacement'].strip():
            raise ValueError('A reviewed replacement cannot be empty')
        action = review.get('action', 'replace')
        if action == 'insert_missing_line':
            # Explicitly source-checked omissions need two adjacent anchors.
            # Never infer or auto-insert a line from linguistic plausibility.
            following = review.get('following_line')
            hits = [i for i in range(1, len(lines))
                    if lines[i-1]['text'] == review['preceding_line']
                    and lines[i]['text'] == following]
            if review['original'] != '' or not following or len(hits) != 1 or any(
                    row['text'] == review['replacement'] for row in lines):
                raise ValueError('Missing-line review needs unique adjacent source anchors')
            lines.insert(hits[0], {'text': review['replacement'], 'confidence': None,
                                  'original_text': None, 'original_confidence': None,
                                  'source_reviewed_correction': True,
                                  'source_reviewed_insertion': True})
        elif action == 'replace':
            hits = [i for i, row in enumerate(lines) if row['text'] == review['original'] and i > 0
                    and lines[i-1]['text'] == review['preceding_line']]
            if len(hits) != 1 or review['original'] == review['replacement']:
                raise ValueError('Reviewed OCR line or context changed or is ambiguous')
            line = lines[hits[0]]
            line['original_text'] = line['text']
            line['original_confidence'] = line['confidence']
            line['confidence'] = None  # A source review has no model probability.
            line['text'] = review['replacement']
            line['source_reviewed_correction'] = True
        else:
            raise ValueError('Unknown source-review action')
        output['pages'][page-1] = ' '.join(row['text'] for row in lines)
        applied.append(deepcopy(review))
    output['source_reviewed_corrections'] = applied
    output['review_required'] = True
    return output

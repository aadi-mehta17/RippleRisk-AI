"""Preserve OCR evidence and flag unsafe numeric punctuation without repairing it."""
import re
from datetime import datetime


def monetary_candidate(text):
    return bool(re.fullmatch(r'[+-]?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})\.\d{2}', text))


def retry_numeric_lines(image, engine, result):
    """Re-read a numeric-only crop; retain original evidence and require review.

    Never insert digits or infer a financial value from table context. A retry
    must preserve every digit, sign and final decimal places, parse as a grouped
    amount, and improve recognition confidence. Dates are not monetary repairs.
    """
    recovered = []
    audit = []
    for box, original, confidence in result or []:
        text = original
        if re.fullmatch(r'[+-]?\d[\d,]*(?:\.\d+){2,}', original):
            try:
                datetime.strptime(original, '%d.%m.%Y')
                is_date = True
            except ValueError:
                is_date = False
            if not is_date:
                xs = [p[0] for p in box];ys = [p[1] for p in box]
                x1, x2 = max(0, int(min(xs))), min(image.shape[1], int(max(xs))+1)
                y1, y2 = max(0, int(min(ys))), min(image.shape[0], int(max(ys))+1)
                if x2>x1 and y2>y1:
                    candidates, _ = engine(image[y1:y2, x1:x2], use_det=False, use_cls=False)
                    if candidates and len(candidates)==1:
                        candidate, score = candidates[0]
                        same_digits = re.sub(r'\D', '', candidate)==re.sub(r'\D', '', original)
                        same_sign = candidate.startswith('-')==original.startswith('-') and candidate.startswith('+')==original.startswith('+')
                        same_decimal = candidate.rsplit('.', 1)[-1]==original.rsplit('.', 1)[-1]
                        if (monetary_candidate(candidate) and same_digits and same_sign and same_decimal
                                and float(score)>=.9 and float(score)>float(confidence)+.01):
                            audit.append({'original_text': original, 'retry_text': candidate,
                                          'original_confidence': float(confidence), 'retry_confidence': float(score),
                                          'method': 'numeric-only bounding-box re-recognition; no digit changes',
                                          'review_required': True})
                            text, confidence = candidate, score
        recovered.append([box, text, confidence])
    return recovered, audit


def numeric_warnings(text):
    return sorted(set(re.findall(r'(?<![\w.])\d[\d,]*(?:\.\d+){2,}(?![\w.])', text)))


def recognized_page(result):
    accepted = []
    rejected = 0
    for box, text, confidence in result or []:
        if float(confidence) < .7:
            rejected += 1
            continue
        accepted.append({'text': str(text), 'confidence': float(confidence),
                         'box': [[float(v) for v in point] for point in box]})
    text = ' '.join(item['text'] for item in accepted)
    return text, {'accepted_lines': accepted, 'low_confidence_lines_omitted': rejected,
                  'ambiguous_numeric_tokens': numeric_warnings(text),
                  'financial_values_auto_verified': False}

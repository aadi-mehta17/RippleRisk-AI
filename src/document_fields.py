"""Conservative literal disclosure fields and limits on draft-status inference."""
import re

_CIN_QUERY = re.compile(r'\bCIN\b|\b(?:corporate|company)\s+identification\s+number\b', re.I)
_CIN_FIELD = re.compile(
    r'\b(?:CIN|corporate\s+identification\s+number)\b'
    r'(?:\s+of\s+(?:the\s+)?(?P<subject>target\s+company|company))?'
    r'\s*(?:is\s*)?[:\-]?\s*(?P<value>[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6})\b', re.I)


def cin_field_priority(question, text):
    if not _CIN_QUERY.search(question):
        return 0
    fields = list(_CIN_FIELD.finditer(text))
    if re.search(r'\btarget\s+company\b', question, re.I) and any(
            re.fullmatch(r'target\s+company', m['subject'] or '', re.I) for m in fields):
        return 2
    return int(bool(fields))


def cin_answer(question, pages):
    if not _CIN_QUERY.search(question):
        return None
    if not any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', question, re.I)
               for page in pages for alias in page.get('issuer_aliases', []) if alias):
        return None
    fields = [(m['value'].upper(), page['url'], m['subject'] or '')
              for page in pages for m in _CIN_FIELD.finditer(page['text'])]
    if re.search(r'\btarget\s+company\b', question, re.I):
        target = [row for row in fields if re.fullmatch(r'target\s+company', row[2], re.I)]
        if target:
            fields = target
    values = {row[0] for row in fields}
    if len(values) == 1:
        value = next(iter(values))
        return (f'The retrieved filing prints CIN {value}. This quotes the source field; '
                'it does not independently verify current company registration. Source: '
                + ' | '.join(dict.fromkeys(url for code, url, _ in fields if code == value)))
    return ('The retrieved passages do not establish one unambiguous printed CIN for that question. '
            'Do not substitute another number or infer a verified registration. Sources: '
            + ' | '.join(dict.fromkeys(page['url'] for page in pages)))


def draft_completion_answer(question, pages):
    if not (re.search(r'\b(acquisition|transaction|offer)\b', question, re.I)
            and re.search(r'\b(complet\w*|closed|closing)\b', question, re.I)
            and re.search(r'\b(already|has|have|prove|confirm|establish)\b', question, re.I)):
        return None
    drafts = [page for page in pages if re.search(r'\bdraft\b', page['title'], re.I)]
    if not drafts:
        return None
    # Defer when the excerpt actually contains an indicative completion claim.
    # Absence of this narrowly identified evidence permits only an excerpt-scoped
    # abstention, never a claim that the transaction has or has not completed.
    if any(re.search(r'\b(?:acquisition|transaction|offer)\s+(?:(?:has|have)\s+been|was|is)\s+(?:successfully\s+)?(?:completed|closed)\b',
                     page['text'], re.I) for page in drafts):
        return None
    return ('The retrieved draft-offer excerpts do not establish that the proposed acquisition has completed. '
            'Draft terms or statements about required approvals do not by themselves prove transaction completion; '
            'a dated completion disclosure would be needed. Sources: '
            + ' | '.join(dict.fromkeys(page['url'] for page in drafts)))


def proposal_fields_answer(question, pages):
    """Keep both explicitly unknown fields in a compound purchaser question."""
    if not (re.search(r'\b(purchaser|buyer)\b', question, re.I)
            and re.search(r'\bagreement\b', question, re.I)):
        return None
    text=' '.join(page['text'] for page in pages).replace('(s)', 's')
    unknown=re.search(r'identity\s+of\s+(?:the\s+)?(?:purchasers?|buyers?).{0,40}?not\s+ascertainable',text,re.I)
    unsigned=re.search(r'(?:not\s+entered\s+into\s+any\s+definitive\s+agreement|no\s+definitive\s+sale\s+agreement\s+has\s+been\s+executed)',text,re.I)
    if not (unknown and unsigned):
        return None
    return ('As of the retrieved notice, the purchaser identity is not ascertainable and no definitive '
            'sale agreement has been executed. These are the notice\'s qualifications, not verification '
            'of the transaction\'s current status. Sources: '
            + ' | '.join(dict.fromkeys(page['url'] for page in pages)))

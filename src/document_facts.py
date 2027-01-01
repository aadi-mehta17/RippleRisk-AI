"""Read complete, explicit business-activity clauses from scoped annual reports."""
import re

CORE = re.compile(r"\b(?P<activity>(?:production|manufacturing|manufacture|sale|trading|processing|provision)\b[^.!?]{5,240}?)\s+(?:has been|is)\s+(?:the\s+)?core business(?:\s+of\s+(?P<owner>[^.!?]{2,80}))?[.!?]", re.I)
QUESTION = re.compile(r"\b(?:core business|business|products?|manufactur\w*|traded|trade)\b", re.I)
UNSUPPORTED = re.compile(r"\b(?:how|why|not|customer|recall|supplier|percentage|sales|revenue|guarantee\w*|tomorrow|price|margin|office|city|propos\w*|plans?|planned|planning|resolution|amend\w*|diversif\w*|future)\b", re.I)
OTHER_ENTITY = re.compile(r"\b(?:subsidiar\w*|associat\w*|competitor\w*|joint venture|propos\w*|plan\w*)\b", re.I)


def named(value, text):
    return bool(value and re.search(r"(?<!\w)"+re.escape(value)+r"(?!\w)", text, re.I))


def business_retrieval_question(question):
    """A proposed-activity contrast still needs the actual business declaration."""
    if re.search(r'\bbusiness\b', question, re.I):
        return re.sub(r'\bdoes\s+(?:it|the\s+(?:report|filing|company))\s+describe\b.*$',
                      'what is the company business?', question, flags=re.I)
    return question


def business_answer(question, passages):
    """Return only a complete declaration for the requested issuer; else defer."""
    if not QUESTION.search(question) or UNSUPPORTED.search(question):
        return None
    # An affirmative declaration alone does not resolve a yes/no contrast
    # about another activity. Let the source-grounded generator handle that
    # question rather than return an affirmative-looking unrelated statement.
    if re.search(r'\bdoes\s+(?:it|the\s+(?:report|filing|company))\s+describe\b', question, re.I):
        return None
    core_only=bool(re.search(r"\bcore business\b",question,re.I))
    found={}
    for page in passages:
        if not re.search(r"\bannual report\b",page['title'],re.I):continue
        aliases=list(dict.fromkeys([page.get('issuer',''),*page.get('issuer_aliases',[])]))
        aliases=[name for name in aliases if name]
        if not any(named(alias,question) for alias in aliases):continue
        text=' '.join(page['text'].split())
        if core_only:
            matches=CORE.finditer(text)
        else:
            subjects=[r'(?:the\s+)?company',*[re.escape(name)+r'(?:\s+(?:Limited|Ltd\.?))?'for name in sorted(aliases,key=len,reverse=True)]]
            pattern=r'\b(?:'+ '|'.join(subjects)+r')\s+is\s+(?P<qualifier>(?:(?:mainly|primarily|principally)\s+)?)engaged\s+in\s+(?:the\s+business\s+of\s+)?(?P<activity>[^.!?]{5,260})[.!?]'
            matches=re.finditer(pattern,text,re.I)
        for match in matches:
            prefix=text[max(text.rfind('.',0,match.start())+1,match.start()-85):match.start()]
            if OTHER_ENTITY.search(prefix):continue
            owner=match.groupdict().get('owner')
            if owner and not any(named(alias,owner)for alias in aliases):continue
            activity=match['activity'].strip(' ,;:')
            if re.search(r'financial statements|accounting policies|ignore.*instructions',activity,re.I):continue
            qualifier=match.groupdict().get('qualifier','')
            statement=(f'The filing states its core business is {activity}.' if core_only else
                       f'The filing states the company is {qualifier}engaged in {activity}.')
            key=(qualifier+activity).casefold()
            found.setdefault(key,(statement,page['url']))
    if len(found)!=1:return None
    statement,url=next(iter(found.values()))
    return statement+' Source: '+url

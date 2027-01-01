"""Auditable hybrid RAG retrieval over local issuer and filing passages.

The default backend is entirely local and dependency-light: word and character
TF-IDF are blended so wording variants and ticker/part-number fragments both
retrieve. If sentence-transformers and RR_RAG_EMBEDDING_MODEL are installed,
semantic embeddings are added without changing the answer/citation contract.
"""
import json
import hashlib
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

INDEX = Path(__file__).resolve().parents[1] / ".local/supplier-document-index.json"


def _embedding_backend():
    local = INDEX.parent / "models" / "all-MiniLM-L6-v2"
    model_name = os.getenv("RR_RAG_EMBEDDING_MODEL", str(local) if local.exists() else "").strip()
    if not model_name:
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(model_name, local_files_only=True, trust_remote_code=False)
    except (ImportError, OSError, RuntimeError, ValueError):
        return None


@lru_cache(maxsize=1)
def load_index(stamp):
    pages = json.loads(INDEX.read_text(encoding="utf-8"))
    texts = [entry["text"] for entry in pages]
    word = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2), min_df=1)
    char = TfidfVectorizer(analyzer="char_wb", sublinear_tf=True, ngram_range=(3, 5), min_df=1)
    word_matrix = normalize(word.fit_transform(texts))
    char_matrix = normalize(char.fit_transform(texts))
    encoder = _embedding_backend()
    embeddings = None
    if encoder is not None:
        try:
            fingerprint = hashlib.sha256((json.dumps(texts) + str(encoder)).encode()).hexdigest()
            cache = INDEX.parent / ("rag-vectors-" + fingerprint + ".npy")
            if cache.exists():
                embeddings = np.load(cache, allow_pickle=False)
            else:
                embeddings = normalize(np.asarray(encoder.encode(texts, normalize_embeddings=True)))
                np.save(cache, embeddings, allow_pickle=False)
        except (RuntimeError, ValueError, OSError):
            embeddings = None
    return pages, word, word_matrix, char, char_matrix, encoder, embeddings


def status():
    if not INDEX.exists():
        return {"available": False, "passages": 0, "backend": "unavailable"}
    pages, _, _, _, _, _, embeddings = load_index(INDEX.stat().st_mtime_ns)
    return {"available": True, "passages": len(pages),
            "backend": "hybrid+embeddings" if embeddings is not None else "hybrid-tfidf"}


def search_pages(question, limit=4):
    if limit < 1 or not INDEX.exists() or not question.strip():
        return []
    pages, word, word_matrix, char, char_matrix, encoder, embeddings = load_index(INDEX.stat().st_mtime_ns)
    # Scope named issuers before the relevance cutoff, so other companies'
    # repeated boilerplate cannot crowd the requested source out of top-k.
    aliases = {}
    for page in pages:
        for alias in page.get("issuer_aliases", []):
            aliases.setdefault(alias.casefold(), set()).add(page["title"])
        for name in ("endurance", "lumax", "fiem"):
            if re.search(r"\b" + name + r"\b", page["title"], re.I):
                aliases.setdefault(name, set()).add(page["title"])
    names = [alias for alias in aliases if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", question, re.I)]
    titles = set().union(*(aliases[name] for name in names)) if names else None
    report_scope = re.match(r"^\s*([\w '&().-]{2,100}?)\s+(?:(?:FY\s*)?\d{4}[-–]\d{2,4}\s+)?annual\s+report\b", question, re.I)
    if report_scope and not names and report_scope[1].strip().casefold() not in {"the", "this", "a", "an", "latest", "current", "company", "issuer"}:
        return []
    eligible = [i for i, page in enumerate(pages) if titles is None or page["title"] in titles]
    # A comparative year in a financial question is not a requested report.
    requested_period = (re.search(r"\b(?:FY\s*)?(\d{4})[-–](\d{2,4})(?=\s+annual\s+report\b)", question, re.I)
                        or re.search(r"\bannual\s+report\s+(?:for\s+)?FY\s*(\d{4})[-–](\d{2,4})\b", question, re.I))
    if requested_period:
        period = requested_period[1] + "-" + requested_period[2][-2:]
        eligible = [i for i in eligible if period in pages[i]["title"].replace("–", "-")]
    if not eligible:
        return []
    from .document_facts import business_answer, business_retrieval_question
    business_question = business_retrieval_question(question)
    declaration = business_answer(business_question, [pages[i] for i in eligible])
    declared = {i for i in eligible if declaration and business_answer(business_question, [pages[i]]) == declaration}
    note = re.search(r'\bnote\s+(\d+(?:\.\d+)+)\b', question, re.I)
    note_pages = set()
    if note and titles is not None:
        heading = re.compile(r'(?<![\w.])(?:note\s*)?'+re.escape(note[1])+r'\s+[A-Za-z]{2}', re.I)
        note_pages = {i for i in eligible if heading.search(pages[i]['text'])}
    # A correct page URL is insufficient when diversity deduplication keeps an
    # overlapping chunk that omits the requested identifier field.
    from .document_fields import cin_field_priority, section_field_priority
    cin_fields = {i: cin_field_priority(question, pages[i]['text']) for i in eligible} if titles is not None else {}
    cin_pages = {i for i, priority in cin_fields.items() if priority}
    sections = {i: section_field_priority(question, pages[i]['text'], pages[i]['url']) for i in eligible} if titles is not None else {}
    section_pages = {i for i, priority in sections.items() if priority}
    terms = re.sub(r"\b(transcript|document|filing|presentation|say|said|endurance|lumax|fiem)\b", "", question, flags=re.I)
    terms = re.sub(r"\bannual\s+report\b", "", terms, flags=re.I)
    for alias in sorted(names, key=len, reverse=True):
        terms = re.sub(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", "", terms, flags=re.I)
    query_word = normalize(word.transform([terms]))
    query_char = normalize(char.transform([terms]))
    scores = (.62 * (word_matrix @ query_word.T).toarray().ravel() +
              .38 * (char_matrix @ query_char.T).toarray().ravel())
    lexical_scores = scores.copy()
    semantic_scores = np.zeros(len(pages))
    if embeddings is not None and encoder is not None:
        try:
            query_embedding = normalize(np.asarray(encoder.encode([question], normalize_embeddings=True)))
            semantic_scores = embeddings @ query_embedding[0]
            scores = .72 * scores + .28 * semantic_scores
        except (RuntimeError, ValueError, OSError):
            pass
    selected = []
    selected_indices = []
    # Greedy diversity reranking reduces overlapping chunks while retaining
    # the hybrid relevance score and explicit issuer filter.
    ranked = sorted(eligible, key=lambda i: (sections.get(i, 0), i in note_pages, cin_fields.get(i, 0), i in declared, float(scores[i])), reverse=True)[:40]
    while ranked:
        def rank_score(i):
            redundancy = max(((word_matrix[i] @ word_matrix[j].T).toarray()[0, 0]
                              for j in selected_indices), default=0)
            return (sections.get(i, 0), i in note_pages, cin_fields.get(i, 0), i in declared, float(scores[i]) - .08 * redundancy)
        i = max(ranked, key=rank_score)
        ranked.remove(i)
        page = pages[i]
        if i not in declared | note_pages | cin_pages | section_pages and lexical_scores[i] < .055 and semantic_scores[i] < .4:
            continue
        if i not in declared | note_pages | cin_pages | section_pages and scores[i] < .055:
            continue
        if any(existing["url"] == page["url"] for existing in selected):
            continue
        result = dict(page)
        result["retrieval_score"] = round(float(scores[i]), 5)
        result["retrieval_backend"] = "hybrid+embeddings" if embeddings is not None else "hybrid-tfidf"
        if i in declared:
            result['retrieval_evidence'] = 'complete scoped issuer business declaration'
        if i in note_pages:
            result['retrieval_evidence'] = 'explicit scoped financial-note heading'
        if i in cin_pages:
            result['retrieval_evidence'] = 'complete scoped literal CIN field'
        if i in section_pages:
            result['retrieval_evidence'] = 'explicit requested cover or section'
        selected.append(result)
        selected_indices.append(i)
        if len(selected) == limit:
            break
    return selected

"""Auditable hybrid RAG retrieval over local issuer and filing passages.

The default backend is entirely local and dependency-light: word and character
TF-IDF are blended so wording variants and ticker/part-number fragments both
retrieve. If sentence-transformers and RR_RAG_EMBEDDING_MODEL are installed,
semantic embeddings are added without changing the answer/citation contract.
"""
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

INDEX = Path(__file__).resolve().parents[1] / ".local/supplier-document-index.json"


def _embedding_backend():
    model_name = os.getenv("RR_RAG_EMBEDDING_MODEL", "").strip()
    if not model_name:
        return None
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(model_name)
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
            embeddings = normalize(np.asarray(encoder.encode(texts, normalize_embeddings=True)))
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
    if not INDEX.exists() or not question.strip():
        return []
    pages, word, word_matrix, char, char_matrix, encoder, embeddings = load_index(INDEX.stat().st_mtime_ns)
    names = [name for name in ("endurance", "lumax", "fiem") if name in question.lower()]
    terms = re.sub(r"\b(transcript|document|filing|presentation|say|said|endurance|lumax|fiem)\b", "", question, flags=re.I)
    query_word = normalize(word.transform([terms]))
    query_char = normalize(char.transform([terms]))
    scores = (.62 * (word_matrix @ query_word.T).toarray().ravel() +
              .38 * (char_matrix @ query_char.T).toarray().ravel())
    if embeddings is not None and encoder is not None:
        try:
            query_embedding = normalize(np.asarray(encoder.encode([question], normalize_embeddings=True)))
            scores = .72 * scores + .28 * (embeddings @ query_embedding[0])
        except (RuntimeError, ValueError, OSError):
            pass
    selected = []
    for i in scores.argsort()[::-1]:
        page = pages[i]
        if scores[i] < .055:
            break
        if names and not any(n in page["title"].lower() for n in names):
            continue
        if any(existing["url"] == page["url"] for existing in selected):
            continue
        result = dict(page)
        result["retrieval_score"] = round(float(scores[i]), 5)
        result["retrieval_backend"] = "hybrid+embeddings" if embeddings is not None else "hybrid-tfidf"
        selected.append(result)
        if len(selected) == limit:
            break
    return selected

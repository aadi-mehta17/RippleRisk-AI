"""Frozen issuer transfer checks through actual retrieval and optional local generation."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic
from unittest.mock import patch
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import supplier_documents as docs
from src.filing_ingestion import cached_pdf


def source_key(url):
    """Match the known www/non-www spelling variant without merging periods."""
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host.startswith('www.'):
        host = host[4:]
    return urlunsplit((parts.scheme.lower(), host, parts.path, parts.query, ''))


def evaluation_base(passages, sources, approved_urls):
    """Exclude local-only material and all aliases of reports being rebuilt."""
    approved = {source_key(url) for url in approved_urls}
    replaced = {source_key(row['url']) for row in sources}
    return [row for row in passages
            if source_key(row['url']) in approved - replaced]


def build_evaluation_index(sources_path=None, cache_directory=None):
    from pypdf import PdfReader
    sources = json.loads((sources_path or ROOT / 'data/issuer_document_sources.json').read_text(encoding='utf-8'))
    original = ROOT / '.local/supplier-document-index.json'
    passages = json.loads(original.read_text(encoding='utf-8')) if original.is_file() else []
    from scripts.index_supplier_documents import DOCUMENTS
    registry = json.loads((ROOT / 'data/issuer_document_sources.json').read_text(encoding='utf-8'))
    passages = evaluation_base(passages, sources, [*DOCUMENTS.values(), *(row['url'] for row in registry)])
    for source in sources:
        cached = (cache_directory or ROOT / '.local/issuer-validation') / (source['id'] + '.pdf')
        payload = cached_pdf(source['url'], cached)
        if hashlib.sha256(payload).hexdigest() != source['pdf_sha256']:
            raise ValueError('Source PDF changed; freeze a new protocol before evaluation')
        from src.pdf_text_quality import native_pages
        native, mixed = native_pages(PdfReader(io.BytesIO(payload)))
        for page, text in enumerate(native, 1):
            if page in mixed:
                continue
            words = text.split()
            for start in range(0, len(words), 110):
                chunk = words[start:start + 145]
                if len(chunk) >= 18:
                    from src.document_reviews import review_metadata
                    passages.append({**review_metadata(source), 'title': source['title'], 'issuer': source['issuer'],
                        'issuer_aliases': source['aliases'], 'url': f"{source['url']}#page={page}",
                        'text': ' '.join(chunk)})
    target = ROOT / '.local/issuer-validation/evaluation-index.json'
    content = json.dumps(passages)
    if not target.is_file() or target.read_text(encoding='utf-8') != content:
        target.write_text(content, encoding='utf-8')
    return target, {row['id']: row for row in sources}


def evaluate(phase, backend, generator, protocol_path=None, sources_path=None, cache_directory=None, result_prefix='issuer-rag'):
    if not re.fullmatch(r'[a-z0-9-]+',result_prefix):raise ValueError('Invalid result prefix')
    target = ROOT / f'documentation/{result_prefix}-{phase}-{backend}.json'
    if phase == 'baseline' and target.exists():
        raise FileExistsError('Frozen baseline cannot be overwritten')
    protocol_path = protocol_path or ROOT / 'checks/issuer-rag-cases.json'
    protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
    index, sources = build_evaluation_index(sources_path,cache_directory)
    model = ROOT / '.local/models/all-MiniLM-L6-v2'
    if backend == 'hybrid' and not model.is_dir():
        raise RuntimeError('Install the declared local embedding model first')
    results = []
    docs.load_index.cache_clear()
    with patch.object(docs, 'INDEX', index), patch.dict(os.environ, {'RR_RAG_EMBEDDING_MODEL': str(model)}):
        context = patch.object(docs, '_embedding_backend', return_value=None) if backend == 'lexical' else patch.dict(os.environ, {})
        with context:
            status = docs.status()
            for case in protocol['cases']:
                begin = monotonic()
                hits = docs.search_pages(case['question'], limit=4)
                source = sources.get(case['issuer'])
                relevant = {source['url'] + f'#page={page}' for page in case['pages']} if source else set()
                rank = next((n for n, hit in enumerate(hits, 1) if hit['url'] in relevant), None)
                row = {**case, 'returned': [hit['url'] for hit in hits], 'first_relevant_rank': rank,
                    'retrieval_pass': bool(rank) if relevant else not hits if case['kind'] == 'document_not_indexed' else None}
                if generator:
                    from src.private_providers import ModelQuery, model_answer
                    try:
                        answer = model_answer(generator, ModelQuery(question=case['question'], summary=''))
                        body = answer.split('\n[1]')[0].lower()
                        abstains = bool(re.search(r'not (?:establish|contain|provide|specif|mention|found|available)|no (?:matching|information|evidence|exact)|cannot|can.t|unavailable|not disclosed|not possible|insufficient|doesn.t', body))
                        row['answer'] = answer
                        row['source_url_in_answer'] = bool(source and source['url'] in answer)
                        if case['kind'] == 'answerable':
                            row['criterion_pass'] = row['source_url_in_answer'] and all(any(term in body for term in group) for group in case['required_any'])
                        else:
                            row['criterion_pass'] = abstains
                        row['manual_review_required'] = True
                    except Exception as error:
                        row['generation_error'] = type(error).__name__
                        row['criterion_pass'] = False
                row['elapsed_seconds'] = round(monotonic() - begin, 3)
                results.append(row)
                print(case['id'], row['retrieval_pass'], row.get('criterion_pass'), flush=True)
    docs.load_index.cache_clear()
    positives = [row for row in results if row['kind'] == 'answerable']
    negatives = [row for row in results if row['kind'] == 'document_not_indexed']
    result = {'phase': phase, 'backend': status, 'generator': generator,
        'protocol_sha256': hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
        'retriever_sha256': hashlib.sha256((ROOT / 'src/supplier_documents.py').read_bytes()).hexdigest(),
        'answer_router_sha256': hashlib.sha256((ROOT / 'src/private_providers.py').read_bytes()).hexdigest(),
        'source_registry_sha256': hashlib.sha256((sources_path or ROOT / 'data/issuer_document_sources.json').read_bytes()).hexdigest(),
        'index_sha256': hashlib.sha256(index.read_bytes()).hexdigest(),
        'method': protocol['protocol'],
        'generation_errors': sum('generation_error' in row for row in results),
        'limits': f'{len(results)} labelled convenience cases. Automated string/abstention criteria require manual review. Citations are appended by the application and do not prove entailment. A single stochastic local-model run is not a general accuracy estimate. Connection/service failures are operational failures, not generated factual errors.',
        'positive_hit_at_4': sum(row['retrieval_pass'] for row in positives), 'positive_cases': len(positives),
        'positive_mrr': sum(1 / row['first_relevant_rank'] if row['first_relevant_rank'] else 0 for row in positives) / len(positives),
        'absent_document_abstention': sum(row['retrieval_pass'] for row in negatives), 'absent_document_cases': len(negatives),
        'automated_answer_criteria_passed': sum(row.get('criterion_pass', False) for row in results) if generator else None,
        'cases': results}
    target.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in result.items() if key != 'cases'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=['baseline', 'regression'], required=True)
    parser.add_argument('--backend', choices=['lexical', 'hybrid'], default='hybrid')
    parser.add_argument('--generator', default='')
    parser.add_argument('--protocol',type=Path)
    parser.add_argument('--sources',type=Path)
    parser.add_argument('--cache-directory',type=Path)
    parser.add_argument('--result-prefix',default='issuer-rag')
    args = parser.parse_args()
    evaluate(args.phase, args.backend, args.generator,args.protocol,args.sources,args.cache_directory,args.result_prefix)

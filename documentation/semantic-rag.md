# Local semantic RAG

Install with the project interpreter:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-rag-optional.txt
.venv\Scripts\python.exe scripts/index_supplier_documents.py
.venv\Scripts\python.exe -m scripts.setup_rag
.venv\Scripts\python.exe -m scripts.evaluate_rag_retrieval
```

Setup downloads `sentence-transformers/all-MiniLM-L6-v2` into
`.local/models/all-MiniLM-L6-v2`. The application automatically detects this
directory. Runtime uses local files only; no API key or inference service is
needed for embeddings. The initial download needs internet access.

Retrieval combines word and character TF-IDF with normalized dense vectors.
Exact cosine search is appropriate for this small corpus; a separate vector
database is unnecessary. Vectors are persisted as NumPy arrays keyed by corpus
and model fingerprint. Changed passages automatically receive a new cache.
Candidates are reranked for relevance and reduced overlap, filtered by issuer,
and returned with source pages and scores. Low-evidence queries can abstain.

The research assistant passes retrieved passages to the configured local Ollama
model and appends source URLs. Full generation needs that local service running;
retrieval and its evaluation can run independently. Restart the dashboard after
installing the embedding model to clear any previously cached lexical index.

`/api/research/rag-status` must report `hybrid+embeddings` once installed.
The evaluation JSON contains development questions, including paraphrases;
it is a smoke check, not evidence of general accuracy on unseen filings.

The daily script discovers filings and refreshes the passage index. PDFs with
empty summaries are eligible for extraction. Source pages remain available for
checking speaker attribution and unsupported claims. Scanned PDFs still need
OCR; extraction does not establish a verified supplier relationship by itself.

Local model files, cached filings, generated vectors, and private provider
settings are excluded from Git. Another laptop must run the setup steps.

## Additional issuer transfer validation

The reviewed registry `data/issuer_document_sources.json` adds four complete
annual reports, bringing the current seven-document corpus to 1,366 passages.
PDF fingerprints pin the reviewed inputs. New registry PDFs are cached and
validated before publication. The sharing script accepts their exact reviewed
source URLs without importing private account data or provider settings.

The frozen twenty-case protocol is in `checks/issuer-rag-cases.json`. It includes
eight source-page questions, four future-price questions, four missing customer
share questions and four absent-report controls. Run:

```powershell
.venv\Scripts\python.exe scripts/evaluate_issuer_rag.py --phase regression --backend hybrid --generator qwen2.5:1.5b-instruct
.venv\Scripts\python.exe scripts/evaluate_issuer_rag.py --phase regression --backend lexical
```

The baseline is preserved and refuses overwrite. It exposed an annual-report
dispatch failure and cross-issuer retrieval. The revised route uses documents,
filters issuer/fiscal scope before top-k, and rejects unsupported report names
in the explicit leading-issuer annual-report form. This is not a universal
entity recognizer. Pure lexical retrieval found six of eight labelled pages;
hybrid retrieval found eight. The earlier full local-generation run passed 18/20
narrow answer criteria and produced two incomplete product summaries. A generic
business-declaration reader now preserves complete explicit clauses, qualifiers
and source pages. Both repaired cases passed three actual retrieval repeats;
the current twenty-case run passes all twenty narrow criteria. Ambiguous,
incomplete or subsidiary fields defer to the existing answer path.
Manual review found unrelated repetitive background after one abstention; a
generic stop-after-abstention guard and a separate targeted follow-up address it.

These reports are convenience transfer cases that became regression cases after
fixes. Answer criteria, appended citations and small-sample success do not prove
general factual accuracy. Stochastic answer variation remains a limitation.
See `coverage-model-rag-validation.md` and the preserved raw evaluation files.
Three newly collected issuer reports were also checked in a separate temporary
2,128-passage corpus: three labelled pages and ten narrow answer checks passed
on the first run. They have not been added to the production seven-document
index. Two naturally scanned pages exposed spacing and numeric-punctuation
errors; the strict original 0/2 result and review flags remain. Financial pilot
values are visually source-reviewed, not automatically imported OCR numbers.
See `dec29-price-rag-followup.md` for the complete follow-up and limitations.

The later OCR upgrade uses a pinned English recognizer plus a restricted numeric-only crop retry, retaining original readings and review flags. Both known scan regressions now pass, after preserving the earlier 0/2 result; the first English run on three additional labelled pages passed 3/3. Unreviewed OCR is quarantined from automatic RAG indexing, including partial OCR from failed runs. See `ocr-coverage-model-followup.md` for the scope and limits.

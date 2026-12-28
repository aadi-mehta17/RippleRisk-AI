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

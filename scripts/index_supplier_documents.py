"""Index reviewed public issuer PDFs and discovered filing excerpts locally."""
import io
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

try:
    from pypdf import PdfReader
except ModuleNotFoundError:  # Optional dependency for PDF refreshes.
    PdfReader = None

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.filing_ingestion import extract_pdf, cached_pdf, searchable_pages
DOCUMENTS = {
    "Fiem investor call, November 2020": "https://www.fiemindustries.com/uploads/template-docs/f5cc1aff-46b5-4eab-9c68-f097ec0403b9.pdf",
    "Lumax Industries investor presentation, May 2023": "https://www.lumaxworld.in/lumaxindustries/pdf/InvestorPresentation29052023.pdf",
    "Endurance investor call, August 2021": "https://www.endurancegroup.com/wp-content/uploads/2022/11/12-08-2021-Conference-Call-Transcript-Q1-FY-2022.pdf",
}


def build():
    passages = []
    review = []
    registry = ROOT / 'data/issuer_document_sources.json'
    additional = json.loads(registry.read_text(encoding='utf-8')) if registry.is_file() else []
    documents = {**DOCUMENTS, **{row['title']: row['url'] for row in additional}}
    metadata = {row['title']: row for row in additional}
    target = ROOT / ".local" / "supplier-document-index.json"
    if PdfReader is None and target.exists():
        # Keep the known-good base index usable on runtime-only installations;
        # exchange excerpts can still be appended below without PDF tooling.
        passages.extend(json.loads(target.read_text(encoding="utf-8")))
    else:
        if PdfReader is None:
            raise RuntimeError("Install pypdf to create the initial PDF index")
        for title, url in documents.items():
            cached = ROOT / '.local/filing-pdfs' / (hashlib.sha256(url.encode()).hexdigest()+'.pdf')
            payload = cached_pdf(url, cached)
            source = metadata.get(title)
            if source and hashlib.sha256(payload).hexdigest() != source['pdf_sha256']:
                raise ValueError('Reviewed PDF changed; review the source registry before indexing')
            reader = PdfReader(io.BytesIO(payload))
            from src.pdf_text_quality import native_pages
            native, mixed = native_pages(reader)
            for page, text in enumerate(native, 1):
                if page in mixed:
                    continue
                words = text.split()
                for start in range(0, len(words), 110):
                    chunk = words[start:start + 145]
                    if len(chunk) >= 18:
                        passage = dict(title=title, url=f"{url}#page={page}", text=" ".join(chunk))
                        if source:
                            passage.update(issuer=source['issuer'], issuer_aliases=source['aliases'])
                            from src.document_reviews import review_metadata
                            passage.update(review_metadata(source))
                        passages.append(passage)
    if not set(documents).issubset({p["title"] for p in passages}):
        raise ValueError("All documents must contain searchable text")
    # Feed reviewed exchange discoveries into the same local retrieval index.
    # The excerpt is deliberately treated as evidence, not as an authoritative
    # full filing; source URLs remain attached for review in the answer.
    ledger = ROOT / ".local" / "prospective-suppliers.sqlite3"
    if ledger.exists():
        with sqlite3.connect(ledger) as db:
            rows = db.execute(
                "SELECT issuer, source, excerpt, published FROM filing_discovery "
                "ORDER BY published DESC"
            ).fetchall()
        for issuer, source, excerpt, published in rows:
            words = str(excerpt).split()
            for start in range(0, len(words), 110):
                chunk = words[start:start + 145]
                if len(chunk) >= 18:
                    passages.append(dict(
                        title=f"Exchange filing {issuer or 'unknown issuer'} ({published})",
                        url=source, text=" ".join(chunk)))
            # When pypdf is installed, also cache and extract the complete PDF.
            # Failures are non-fatal: the reviewed excerpt remains searchable.
            if PdfReader is not None and str(source).lower().split("?", 1)[0].endswith(".pdf"):
                cache = ROOT / ".local" / "filing-pdfs"
                cache.mkdir(parents=True, exist_ok=True)
                cached = cache / (hashlib.sha256(str(source).encode()).hexdigest() + ".pdf")
                try:
                    result = extract_pdf(cached_pdf(str(source), cached), ocr=True)
                    review.append({"url": source, **{k:v for k,v in result.items() if k != "pages"}})
                    if not any(result["pages"]):
                        continue
                    # OCR candidates remain in the review ledger, not in RAG
                    # answers before their source page has been reviewed.
                    for page, sheet in searchable_pages(result):
                        words = sheet.split()
                        for start in range(0, len(words), 110):
                            chunk = words[start:start + 145]
                            if len(chunk) >= 18:
                                passages.append(dict(title=f"Exchange filing {issuer or 'unknown issuer'} ({published})",
                                    url=f"{source}#page={page}", text=" ".join(chunk)))
                except (OSError, ValueError, RuntimeError) as exc:
                    review.append({"url": source, "status": "ingestion_failed", "review_required": True, "error_type": type(exc).__name__})
    unique = {}
    for passage in passages:
        passage["chunk_id"] = hashlib.sha256((passage["url"] + passage["text"]).encode()).hexdigest()
        passage["source_type"] = "pdf" if ".pdf" in passage["url"].lower() else "exchange_excerpt"
        passage["page"] = passage["url"].split("#page=")[-1] if "#page=" in passage["url"] else None
        unique[(passage["url"], passage["text"])] = passage
    passages = list(unique.values())
    target.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as out:
        json.dump(passages, out, ensure_ascii=False)
    os.replace(out.name, target)
    (target.parent / "filing-ingestion-review.json").write_text(json.dumps(review, indent=2), encoding="utf-8")
    print(f"Indexed {len(passages)} passages across {len(documents)} reviewed documents.")


if __name__ == "__main__":
    build()

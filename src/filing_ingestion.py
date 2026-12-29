"""Extract PDFs with explicit outcomes; scanned documents enter an OCR queue."""
import io

def extract_pdf(payload, *, ocr=False):
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(payload))
        if reader.is_encrypted and not reader.decrypt(""):
            return {"status": "encrypted", "pages": [], "review_required": True}
        pages = [" ".join((page.extract_text() or "").split()) for page in reader.pages]
    except Exception as exc:
        return {"status": "invalid_pdf", "pages": [], "review_required": True, "error_type": type(exc).__name__}
    if ocr and any(not p for p in pages):
        try:
            import numpy as np
            import pypdfium2 as pdfium
            from rapidocr_onnxruntime import RapidOCR
            engine = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)
            document = pdfium.PdfDocument(payload)
            for i, text in enumerate(pages):
                if not text:
                    bitmap = document[i].render(scale=2)
                    result, _ = engine(np.asarray(bitmap.to_pil()))
                    pages[i] = ' '.join(item[1] for item in (result or []) if item[2] >= .7)
                    bitmap.close()
            document.close()
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            return {"status": "ocr_failed", "pages": pages, "review_required": True, "error_type": type(exc).__name__}
        if all(pages):
            return {"status": "ocr_extracted", "pages": pages, "review_required": True}
    if not any(pages):
        return {"status": "ocr_required", "pages": pages, "review_required": True}
    blank = [i+1 for i,p in enumerate(pages) if not p]
    return {"status": "partial_text" if blank else "text_extracted", "pages": pages,
            "review_required": bool(blank), "blank_pages": blank}

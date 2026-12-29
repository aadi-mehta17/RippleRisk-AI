"""Extract PDFs with explicit outcomes; scanned documents enter an OCR queue."""
import io
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def cached_pdf(url, target, *, refresh=False, opener=None, max_bytes=30_000_000):
    """Cache complete public PDFs atomically; retry damaged prior downloads."""
    from pypdf import PdfReader
    target = Path(target)
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('A public HTTPS document URL is required')

    def usable(payload):
        if not payload.startswith(b'%PDF') or len(payload) > max_bytes:
            return False
        try:
            return bool(PdfReader(io.BytesIO(payload)).trailer.get('/Root'))
        except Exception:
            return False

    if target.is_file() and not refresh:
        previous = target.read_bytes()
        if usable(previous):
            return previous
    try:
        with (opener or urlopen)(Request(url, headers={'User-Agent':'RippleRisk public filing research'}), timeout=25) as response:
            if urlsplit(response.geturl()).scheme != 'https':
                raise ValueError('The document redirected away from HTTPS')
            payload = response.read(max_bytes + 1)
    except (ValueError, OSError):
        raise
    except Exception as error:
        raise RuntimeError('The document download did not complete') from error
    if not usable(payload):
        raise ValueError('The source did not return a complete supported PDF')
    target.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with NamedTemporaryFile(dir=target.parent, suffix='.part', delete=False) as file:
            staged = Path(file.name)
            file.write(payload)
            file.flush()
            os.fsync(file.fileno())
        os.replace(staged, target)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
    return payload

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

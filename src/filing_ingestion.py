"""Extract PDFs with explicit outcomes; scanned documents enter an OCR queue."""
import io
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def searchable_pages(result):
    """Keep native text searchable; quarantine unreviewed OCR and failed runs."""
    status = result.get('status')
    if status not in {'text_extracted', 'partial_text', 'ocr_extracted'}:
        return []
    if status == 'ocr_extracted' and not result.get('ocr', {}).get('pages'):
        return []  # No page provenance means no automatic admission.
    scanned = {row['page'] for row in result.get('ocr', {}).get('pages', [])}
    scanned.update(result.get('image_review_pages', []))
    return [(page, text) for page, text in enumerate(result.get('pages', []), 1)
            if text.strip() and page not in scanned]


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
        from .pdf_text_quality import native_pages
        pages, mixed = native_pages(reader)
    except Exception as exc:
        return {"status": "invalid_pdf", "pages": [], "review_required": True, "error_type": type(exc).__name__}
    needs_ocr = {i for i, text in enumerate(pages) if not text} | {page-1 for page in mixed}
    if ocr and needs_ocr:
        try:
            import numpy as np
            import pypdfium2 as pdfium
            from rapidocr_onnxruntime import RapidOCR
            from .ocr_models import verified_model
            from .ocr_quality import recognized_page, retry_numeric_lines, retry_spacing_lines
            model = verified_model()
            options = {'rec_model_path': str(model)} if model else {}
            engine = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1, **options)
            audit = {'recognizer': 'pinned_english_v3' if model else 'bundled_multilingual',
                     'language_scope': 'English/Latin' if model else 'bundled default',
                     'render_scale': 2, 'pages': []}
            document = pdfium.PdfDocument(payload)
            try:
                for i, text in enumerate(pages):
                    if i in needs_ocr:
                        page = document[i]
                        bitmap = page.render(scale=2)
                        try:
                            image = np.asarray(bitmap.to_pil())
                            result, _ = engine(image)
                            result, spacing = retry_spacing_lines(image, engine, result) if model else (result, [])
                            result, retries = retry_numeric_lines(image, engine, result) if model else (result, [])
                            pages[i], quality = recognized_page(result)
                            quality['numeric_retries'] = retries
                            quality['spacing_retries'] = spacing
                            audit['pages'].append({'page': i+1, 'native_text_before_ocr': text,
                                                   'source_kind': 'mixed_native_image' if i+1 in mixed else 'scan', **quality})
                        finally:
                            bitmap.close()
                            page.close()
            finally:
                document.close()
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            return {"status": "ocr_failed", "pages": pages, "review_required": True, "error_type": type(exc).__name__}
        if all(pages):
            return {"status": "ocr_extracted", "pages": pages, "review_required": True, "ocr": audit, "image_review_pages": mixed}
        return {"status": "partial_text" if any(pages) else "ocr_required", "pages": pages,
                "review_required": True, "blank_pages": [i+1 for i,p in enumerate(pages) if not p], "ocr": audit}
    if not any(pages):
        return {"status": "ocr_required", "pages": pages, "review_required": True}
    blank = [i+1 for i,p in enumerate(pages) if not p]
    return {"status": "partial_text" if blank or mixed else "text_extracted", "pages": pages,
            "review_required": bool(blank or mixed), "blank_pages": blank, "image_review_pages": mixed}

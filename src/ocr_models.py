"""Pinned optional English recognizer; never downloads models during a request."""
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
import os

MODEL = Path(__file__).resolve().parents[1]/'.local/models/en_PP-OCRv3_rec_infer.onnx'
SHA256 = 'ef7abd8bd3629ae57ea2c28b425c1bd258a871b93fd2fe7c433946ade9b5d9ea'
URL = ('https://huggingface.co/SWHL/RapidOCR/resolve/'
       '1cfba2e90fc938db55889873735088de210cc173/PP-OCRv3/en_PP-OCRv3_rec_infer.onnx')


def verified_model(path=MODEL):
    path = Path(path)
    if not path.is_file():
        return None
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError('English OCR model checksum mismatch; rerun scripts/setup_ocr.py')
    return path


def install(path=MODEL):
    path = Path(path)
    try:
        if verified_model(path):
            return path
    except ValueError:
        pass  # A replacement is published only after download verification.
    with urlopen(URL, timeout=60) as response:
        payload = response.read(12_000_001)
    if len(payload) > 12_000_000 or hashlib.sha256(payload).hexdigest() != SHA256:
        raise ValueError('OCR download failed pinned checksum/size verification')
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with NamedTemporaryFile(dir=path.parent, suffix='.part', delete=False) as file:
            staged = Path(file.name)
            file.write(payload)
        os.replace(staged, path)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
    return path

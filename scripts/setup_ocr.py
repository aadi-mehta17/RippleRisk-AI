"""Install the optional pinned English OCR recognizer, without account access."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ocr_models import install, SHA256

if __name__ == '__main__':
    print(f'English OCR model ready: {install()} (sha256 {SHA256})')

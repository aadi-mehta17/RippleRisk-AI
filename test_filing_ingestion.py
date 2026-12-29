import io
import importlib.util
import unittest
@unittest.skipUnless(importlib.util.find_spec('pypdf'), 'Optional PDF extraction dependency unavailable')
class FilingIngestionTests(unittest.TestCase):
    def test_corrupt_scan_and_encryption(self):
        from pypdf import PdfWriter
        from src.filing_ingestion import extract_pdf
        self.assertEqual(extract_pdf(b'broken document')['status'],'invalid_pdf')
        writer=PdfWriter();writer.add_blank_page(width=100,height=100)
        output=io.BytesIO();writer.write(output)
        self.assertEqual(extract_pdf(output.getvalue())['status'],'ocr_required')
        writer.encrypt('unavailable-password');output=io.BytesIO();writer.write(output)
        self.assertEqual(extract_pdf(output.getvalue())['status'],'encrypted')

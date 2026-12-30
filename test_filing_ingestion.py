import io
import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
@unittest.skipUnless(importlib.util.find_spec('pypdf'), 'Optional PDF extraction dependency unavailable')
class FilingIngestionTests(unittest.TestCase):
    def test_mixed_native_and_ocr_pages_keep_only_native_text_searchable(self):
        from src.filing_ingestion import searchable_pages
        result = {'status':'ocr_extracted', 'pages':['Native disclosure','Unreviewed OCR amount'],
                  'ocr':{'pages':[{'page':2}]}}
        self.assertEqual(searchable_pages(result), [(1,'Native disclosure')])
        self.assertEqual(searchable_pages({'status':'ocr_extracted','pages':['Legacy OCR without provenance']}), [])

    def test_failed_extraction_cannot_admit_partial_ocr_to_search(self):
        from src.filing_ingestion import searchable_pages
        self.assertEqual(searchable_pages({'status':'ocr_failed','pages':['Partial scan result']}), [])
        self.assertEqual(searchable_pages({'status':'partial_text','pages':['Native page','']}), [(1,'Native page')])

    def payload(self):
        from pypdf import PdfWriter
        writer=PdfWriter();writer.add_blank_page(width=100,height=100)
        output=io.BytesIO();writer.write(output)
        return output.getvalue()

    def response(self,payload):
        response=Mock()
        response.__enter__=Mock(return_value=response)
        response.__exit__=Mock(return_value=False)
        response.geturl.return_value='https://example.test/filing.pdf'
        response.read.return_value=payload
        return response

    def test_damaged_cache_is_retried_and_valid_cache_is_reused(self):
        from src.filing_ingestion import cached_pdf
        with TemporaryDirectory() as folder:
            target=Path(folder)/'filing.pdf';target.write_bytes(b'partial response')
            payload=self.payload();opener=Mock(return_value=self.response(payload))
            self.assertEqual(cached_pdf('https://example.test/filing.pdf',target,opener=opener),payload)
            self.assertEqual(cached_pdf('https://example.test/filing.pdf',target,opener=opener),payload)
            self.assertEqual(opener.call_count,1)

    def test_failed_refresh_preserves_previous_complete_pdf(self):
        from src.filing_ingestion import cached_pdf
        with TemporaryDirectory() as folder:
            target=Path(folder)/'filing.pdf';payload=self.payload();target.write_bytes(payload)
            for opener in (Mock(side_effect=OSError('Interrupted')),
                           Mock(return_value=self.response(b'<html>not a PDF</html>'))):
                with self.assertRaises((OSError,ValueError)):
                    cached_pdf('https://example.test/filing.pdf',target,opener=opener,refresh=True)
                self.assertEqual(target.read_bytes(),payload)
                self.assertFalse(list(target.parent.glob('*.part')))

    def test_oversized_download_is_not_published(self):
        from src.filing_ingestion import cached_pdf
        with TemporaryDirectory() as folder:
            target=Path(folder)/'filing.pdf'
            with self.assertRaises(ValueError):
                cached_pdf('https://example.test/filing.pdf',target,opener=Mock(return_value=self.response(self.payload())),max_bytes=10)
            self.assertFalse(target.exists())

    def test_corrupt_scan_and_encryption(self):
        from pypdf import PdfWriter
        from src.filing_ingestion import extract_pdf
        self.assertEqual(extract_pdf(b'broken document')['status'],'invalid_pdf')
        writer=PdfWriter();writer.add_blank_page(width=100,height=100)
        output=io.BytesIO();writer.write(output)
        self.assertEqual(extract_pdf(output.getvalue())['status'],'ocr_required')
        writer.encrypt('unavailable-password');output=io.BytesIO();writer.write(output)
        self.assertEqual(extract_pdf(output.getvalue())['status'],'encrypted')

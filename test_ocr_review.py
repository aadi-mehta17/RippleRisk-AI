import hashlib
import unittest
from src.ocr_review import reviewed_candidate
from src.filing_ingestion import searchable_pages


class OcrReviewTests(unittest.TestCase):
    def setUp(self):
        self.payload = b'isolated source fixture'
        self.result = {'status':'ocr_extracted','pages':['SOCIAL ACTIVITY 60'],
                       'review_required':True,'ocr':{'pages':[{'page':1,'accepted_lines':[
                           {'text':'SOCIAL ACTIVITY','confidence':.99}, {'text':'60','confidence':.998}]}]}}
        self.review = {'pdf_sha256':hashlib.sha256(self.payload).hexdigest(),'page':1,
                       'original':'60','replacement':'09','preceding_line':'SOCIAL ACTIVITY',
                       'source':'https://example.test/source.pdf#page=1','reviewed_at':'2026-12-30T16:00:00+00:00',
                       'reason':'Visually checked original page'}

    def test_review_retains_original_evidence_and_quarantine(self):
        out = reviewed_candidate(self.payload,self.result,[self.review])
        self.assertEqual(out['pages'],['SOCIAL ACTIVITY 09'])
        self.assertEqual(self.result['pages'],['SOCIAL ACTIVITY 60'])
        line=out['ocr']['pages'][0]['accepted_lines'][1]
        self.assertEqual(line['original_text'],'60')
        self.assertIsNone(line['confidence'])
        self.assertEqual(line['original_confidence'],.998)
        self.assertTrue(out['review_required'])
        self.assertEqual(searchable_pages(out),[])

    def test_different_pdf_is_rejected(self):
        with self.assertRaises(ValueError):reviewed_candidate(b'changed',self.result,[self.review])

    def test_changed_context_is_rejected(self):
        self.review['preceding_line']='Other heading'
        with self.assertRaises(ValueError):reviewed_candidate(self.payload,self.result,[self.review])

    def test_native_page_cannot_be_relabelled_as_reviewed_ocr(self):
        self.result['ocr']['pages']=[]
        with self.assertRaises(ValueError):reviewed_candidate(self.payload,self.result,[self.review])

    def test_review_requires_timezone(self):
        self.review['reviewed_at']='2026-12-30T16:00:00'
        with self.assertRaises(ValueError):reviewed_candidate(self.payload,self.result,[self.review])

    def test_explicit_missing_line_insertion_retains_raw_and_quarantine(self):
        self.review.update(action='insert_missing_line',original='',replacement='Reviewed source heading',
                           following_line='60')
        output=reviewed_candidate(self.payload,self.result,[self.review])
        self.assertEqual(output['pages'],['SOCIAL ACTIVITY Reviewed source heading 60'])
        self.assertEqual(self.result['pages'],['SOCIAL ACTIVITY 60'])
        line=output['ocr']['pages'][0]['accepted_lines'][1]
        self.assertTrue(line['source_reviewed_insertion'])
        self.assertIsNone(line['confidence'])
        self.assertEqual(searchable_pages(output),[])

    def test_missing_line_insertion_requires_unchanged_two_sided_context(self):
        self.review.update(action='insert_missing_line',original='',replacement='Reviewed source heading')
        with self.assertRaises(ValueError):reviewed_candidate(self.payload,self.result,[self.review])
        self.review['following_line']='Different following line'
        with self.assertRaises(ValueError):reviewed_candidate(self.payload,self.result,[self.review])

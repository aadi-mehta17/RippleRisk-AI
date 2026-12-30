import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from src import supplier_documents as docs


class ComparativeReportTests(unittest.TestCase):
    def search(self, question, rows):
        with TemporaryDirectory() as folder:
            index=Path(folder)/'index.json';index.write_text(json.dumps(rows))
            docs.load_index.cache_clear()
            try:
                with patch.object(docs,'INDEX',index),patch.object(docs,'_embedding_backend',return_value=None):
                    return docs.search_pages(question)
            finally:docs.load_index.cache_clear()

    def page(self,number,text):
        return {'title':'Example FY2025-26 annual report','issuer':'Example','issuer_aliases':['Example'],
                'url':f'https://example.test/annual.pdf#page={number}','text':text}

    def test_comparative_year_does_not_select_a_missing_report(self):
        rows=[self.page(4,'Revenue note 3.8 records share sales in FY2024-25; FY2025-26 has nil revenue.')]
        hits=self.search('Example annual report: what share sales were recorded in FY2024-25 compared with FY2025-26?',rows)
        self.assertTrue(hits)

    def test_explicit_missing_report_period_still_abstains(self):
        rows=[self.page(4,'The Company is engaged in trading activities.')]
        for q in ['Example FY2027-28 annual report: what business operates?',
                  'Example annual report for FY2027-28: what business operates?']:
            self.assertEqual(self.search(q,rows),[])

    def test_complete_business_declaration_precedes_boilerplate(self):
        rows=[self.page(1,'Management discussion analysis business activity company report risk management business activity analysis.'),
              self.page(2,'The Company is engaged in trading activities.')]
        hits=self.search('Example annual report: what business activity does its management discussion identify?',rows)
        self.assertEqual(hits[0]['url'],rows[1]['url'])
        self.assertIn('retrieval_evidence',hits[0])

    def test_explicit_financial_note_precedes_general_revenue_discussion(self):
        rows=[self.page(1,'Revenue sales products financial year revenue sales traded goods general business discussion.'),
              self.page(2,'3.8 Revenue from operations. Traded goods: specialty bearings. FY2025-26 nil; FY2024-25 100.')]
        hits=self.search('Example annual report: in note 3.8, which traded product had revenue in FY2024-25?',rows)
        self.assertEqual(hits[0]['url'],rows[1]['url'])
        self.assertEqual(hits[0]['retrieval_evidence'],'explicit scoped financial-note heading')

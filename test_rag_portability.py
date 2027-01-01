"""CI retrieval checks requiring no private files, downloads or local models."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import supplier_documents as docs


class RagPortabilityTests(unittest.TestCase):
    def test_requested_cover_and_comparison_sections_beat_boilerplate(self):
        rows=[{'title':'Example FY2024-25 annual report','issuer_aliases':['Example'],
            'url':f'https://issuer.test/report#page={page}','text':text} for page,text in [
                (1,'ISIN: INE715F01014. Filing letter to the exchange.'),
                (27,'Nature of Industry: The Company is engaged in IT solutions and website design.'),
                (68,'MANAGEMENT DISCUSSION AND ANALYSIS REPORT 1. INDUSTRY STRUCTURE AND DEVELOPMENTS The Company provides education and coaching.'),
                (51,'The management discussion business description and nature-of-industry disclosure refer to various business reporting requirements. Cover filing letter ISIN disclosure is discussed.')]]
        with tempfile.TemporaryDirectory()as folder:
            path=Path(folder)/'index.json';path.write_text(json.dumps(rows))
            docs.load_index.cache_clear()
            try:
                with patch.object(docs,'INDEX',path),patch.object(docs,'_embedding_backend',return_value=None):
                    cover=docs.search_pages('Example FY2024-25 annual report: quote the ISIN on the cover filing letter.',limit=1)
                    self.assertTrue(cover[0]['url'].endswith('#page=1'))
                    comparison=docs.search_pages('Example FY2024-25 annual report: compare nature-of-industry with the management discussion business description.',limit=2)
                    self.assertEqual({p['url'].split('#')[-1]for p in comparison},{'page=27','page=68'})
                    self.assertEqual(docs.search_pages('Other FY2024-25 annual report: quote the ISIN on the cover.'),[])
            finally:docs.load_index.cache_clear()

    def test_issuer_scope_precedes_top_k_and_unknown_reports_abstain(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'index.json'
            passages=[{'title':'Other annual report','issuer_aliases':['Other'],
                'url':f'https://other.test/report#page={i}','text':'PET bottles packaging manufacturing PET bottles packaging manufacturing'} for i in range(50)]
            passages.append({'title':'Ahimsa FY2024-25 annual report','issuer_aliases':['Ahimsa'],
                'url':'https://issuer.test/report#page=31','text':'Manufacturing PET preforms and bottles for packaging.'})
            path.write_text(json.dumps(passages))
            docs.load_index.cache_clear()
            try:
                with patch.object(docs,'INDEX',path),patch.object(docs,'_embedding_backend',return_value=None):
                    hits=docs.search_pages('Ahimsa annual report: PET bottles packaging manufacturing')
                    self.assertEqual([p['url']for p in hits],['https://issuer.test/report#page=31'])
                    self.assertEqual(docs.search_pages('Unknown Aerospace annual report: PET bottles packaging manufacturing'),[])
                    self.assertEqual(docs.search_pages('Ahimsa FY2025-26 annual report: PET packaging'),[])
            finally:docs.load_index.cache_clear()

    def test_clean_machine_can_index_retrieve_and_report(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.json"
            path.write_text(json.dumps([
                {"title": "Endurance test filing", "url": "https://example.test/a#page=1", "text": "Chetak suspension casting and braking components supplied by Endurance."},
                {"title": "Fiem test filing", "url": "https://example.test/b#page=2", "text": "Suzuki Access uses tail lamps winkers and mirrors supplied by Fiem."},
            ]))
            docs.load_index.cache_clear()
            try:
                with patch.object(docs, "INDEX", path), patch.object(docs, "_embedding_backend", return_value=None):
                    self.assertEqual(docs.status()["passages"], 2)
                    result = docs.search_pages("Fiem filing Suzuki Access mirrors")
                    self.assertEqual([r["url"] for r in result], ["https://example.test/b#page=2"])
                    self.assertEqual(docs.search_pages("xylophonic astrophysics"), [])
            finally:
                docs.load_index.cache_clear()

"""Check supplier retrieval, source attribution and historical study consistency."""
import csv
from unittest import TestCase
from src.supplier_evidence import DATA, LINKS, context, retrieve


class SupplierResearchTests(TestCase):
    def test_exact_vehicle_trace(self):
        rows = retrieve("What did Fiem supply for Suzuki Access?")
        self.assertEqual([row["event"] for row in rows], ["Suzuki Access recall"])
        self.assertIn("recalled cord unverified", context(rows))
        self.assertEqual(len(LINKS[rows[0]["event"]]), 2)

    def test_component_answer_uses_verified_description(self):
        from src.private_providers import ModelQuery, model_answer
        answer = model_answer("local", ModelQuery(question="Which parts did Fiem supply for Suzuki Access?", summary=""))
        self.assertIn("tail lamp, winkers and mirrors", answer)
        self.assertIn("recalled cord unverified", answer)

    def test_transcript_search_is_scoped_to_issuer(self):
        from src.supplier_documents import INDEX, search_pages, status
        if not INDEX.is_file():
            self.skipTest("Private issuer-document index is unavailable")
        self.assertIn(status()["backend"], {"hybrid-tfidf", "hybrid+embeddings"})
        self.assertGreater(status()["passages"], 100)
        pages = search_pages("Endurance transcript on Chetak suspension braking casting")
        self.assertTrue(pages[0]["url"].endswith("#page=15"))
        self.assertTrue(all("retrieval_score" in page for page in pages))
        self.assertTrue(any(p["url"].endswith("#page=17") for p in search_pages("Fiem transcript on Suzuki Access tail lamp winkers mirrors")))

    def test_unrelated_question(self):
        self.assertEqual(retrieve("What is my account balance?"), [])

    def test_document_search_empty_and_invalid_limit(self):
        from src.supplier_documents import search_pages
        self.assertEqual(search_pages(""), [])
        self.assertEqual(search_pages("Chetak", limit=0), [])

    def test_embedding_cache_is_normalized(self):
        from src.supplier_documents import INDEX, load_index
        import numpy as np
        if not INDEX.exists():
            self.skipTest("Local passage index is unavailable")
        pages, _, _, _, _, _, vectors = load_index(INDEX.stat().st_mtime_ns)
        if vectors is None:
            self.skipTest("Embedding model is unavailable")
        self.assertEqual(vectors.shape, (len(pages), 384))
        np.testing.assert_allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)

    def test_source_and_score_integrity(self):
        with DATA.open(newline="") as source:
            rows = list(csv.DictReader(source))
        for row in rows:
            self.assertIn(row["event"], LINKS)
            self.assertEqual(int(row["outcome"]), int(float(row["excess"]) < -.05))
            for model in ["baseline","product"]:
                self.assertAlmostEqual(float(row[model+"_brier"]), (float(row[model])-int(row["outcome"]))**2)

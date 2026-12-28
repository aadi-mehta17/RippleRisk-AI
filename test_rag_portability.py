"""CI retrieval checks requiring no private files, downloads or local models."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src import supplier_documents as docs


class RagPortabilityTests(unittest.TestCase):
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

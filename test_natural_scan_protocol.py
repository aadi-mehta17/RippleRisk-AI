"""Protect untouched first-pass OCR evidence from accidental reruns."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('natural_scans', Path(__file__).parent/'scripts/evaluate_natural_scans.py')
scans = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scans)


class NaturalScanProtocolTests(unittest.TestCase):
    def test_result_prefix_cannot_escape_documentation_directory(self):
        with self.assertRaises(ValueError):
            scans.evaluate(result_prefix='../escape')

    def test_existing_first_pass_is_preserved_before_loading_models_or_sources(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'documentation').mkdir()
            target = root/'documentation/new-first-pass.json'
            target.write_text('original evidence')
            with patch.object(scans, 'ROOT', root), self.assertRaises(FileExistsError):
                scans.evaluate(result_prefix='new-first-pass')
            self.assertEqual(target.read_text(), 'original evidence')


if __name__ == '__main__':
    unittest.main()

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from unittest.mock import Mock
from src.ocr_models import verified_model, install
from src.ocr_quality import recognized_page, numeric_warnings, retry_numeric_lines
from src.ocr_quality import retry_spacing_lines


class OcrQualityTests(unittest.TestCase):
    def test_spacing_retry_requires_two_crop_consensus_and_retains_scores(self):
        import numpy as np
        box=[[5,5],[40,5],[40,15],[5,15]]
        engine=Mock(return_value=([['CONTENTS OF THE REPORT',.95]],None))
        out,audit=retry_spacing_lines(np.zeros((30,50,3)),engine,[(box,'CONTENTS OFTHE REPORT',.96)])
        self.assertEqual(out[0][1],'CONTENTS OF THE REPORT')
        self.assertEqual(engine.call_count,2)
        self.assertEqual(audit[0]['original_text'],'CONTENTS OFTHE REPORT')
        self.assertEqual(len(audit[0]['candidates']),2)
        self.assertTrue(audit[0]['review_required'])

    def test_spacing_retry_cannot_change_letters_digits_or_negation(self):
        import numpy as np
        box=[[5,5],[40,5],[40,15],[5,15]]
        for original,candidate in [('not supplying lamp','supplying lamp'),('not supplying lamp','n ot supplying lamp'),
                                   ('notable activity today','not able activity today'),("doesn't supply pumps","doesn 't supply pumps"),
                                   ('CONTENTS OFTHE REPORT','CONTENTS OF THE REPOST'),('Cash balance 60','Cash balance 09')]:
            engine=Mock(return_value=([[candidate,.99]],None))
            out,audit=retry_spacing_lines(np.zeros((30,50,3)),engine,[(box,original,.96)])
            self.assertEqual(out[0][1],original)
            self.assertEqual(audit,[])

    def test_spacing_retry_abstains_on_disagreement(self):
        import numpy as np
        box=[[5,5],[40,5],[40,15],[5,15]]
        engine=Mock(side_effect=[([['CONTENTS OF THE REPORT',.95]],None),([['CONTENTS OFTHE REPORT',.96]],None)])
        out,audit=retry_spacing_lines(np.zeros((30,50,3)),engine,[(box,'CONTENTS OFTHE REPORT',.96)])
        self.assertEqual(out[0][1],'CONTENTS OFTHE REPORT')
        self.assertEqual(audit,[])

    def test_ambiguous_numeric_punctuation_is_retained_and_flagged(self):
        source = 'Cash 42.488.30; valid 42,488.30 and 4,90,930.57'
        self.assertEqual(numeric_warnings(source), ['42.488.30'])
        text, audit = recognized_page([([[0,0],[10,0],[10,5],[0,5]], source, .99)])
        self.assertEqual(text, source)
        self.assertEqual(audit['ambiguous_numeric_tokens'], ['42.488.30'])
        self.assertFalse(audit['financial_values_auto_verified'])

    def test_negation_spacing_and_confidence_provenance_are_preserved(self):
        box = [[0,0],[10,0],[10,5],[0,5]]
        text, audit = recognized_page([(box,'did not have any borrowings',.95),(box,'no',.4)])
        self.assertEqual(text, 'did not have any borrowings')
        self.assertEqual(audit['low_confidence_lines_omitted'], 1)
        self.assertEqual(audit['accepted_lines'][0]['confidence'], .95)
        self.assertEqual(audit['accepted_lines'][0]['box'], box)

    def test_missing_model_is_explicit_and_corrupt_model_is_rejected(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'ocr.onnx'
            self.assertIsNone(verified_model(path))
            path.write_bytes(b'corrupt')
            with self.assertRaises(ValueError): verified_model(path)

    def test_bad_model_download_preserves_existing_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'ocr.onnx';path.write_bytes(b'previous')
            with patch('src.ocr_models.urlopen') as response:
                response.return_value.__enter__.return_value.read.return_value = b'bad download'
                with self.assertRaises(ValueError): install(path)
            self.assertEqual(path.read_bytes(), b'previous')
            self.assertFalse(list(Path(folder).glob('*.part')))

    def test_empty_ocr_output_never_has_invented_text(self):
        text, audit = recognized_page(None)
        self.assertEqual(text, '')
        self.assertEqual(audit['accepted_lines'], [])

    def test_numeric_retry_preserves_original_and_requires_review(self):
        import numpy as np
        box = [[0,0],[10,0],[10,5],[0,5]]
        engine = Mock(return_value=([['42,488.30',.98]], None))
        rows, audit = retry_numeric_lines(np.zeros((20,20,3)), engine, [(box,'42.488.30',.94)])
        self.assertEqual(rows[0][1], '42,488.30')
        self.assertEqual(audit[0]['original_text'], '42.488.30')
        self.assertTrue(audit[0]['review_required'])

    def test_numeric_retry_rejects_digit_sign_decimal_and_confidence_changes(self):
        import numpy as np
        box = [[0,0],[10,0],[10,5],[0,5]]
        for candidate,score in [('42,488.31',.99),('4,248.83',.99),('424,888.30',.99),('-42,488.30',.99),('42,488.30',.945)]:
            rows, audit = retry_numeric_lines(np.zeros((20,20,3)), Mock(return_value=([[candidate,score]],None)), [(box,'42.488.30',.94)])
            self.assertEqual(rows[0][1], '42.488.30')
            self.assertEqual(audit, [])

    def test_numeric_retry_never_changes_dates_or_narratives(self):
        import numpy as np
        box = [[0,0],[10,0],[10,5],[0,5]]
        engine = Mock()
        source = [(box,'31.03.2026',.99),(box,'Borrowings 42.488.30',.99)]
        rows, audit = retry_numeric_lines(np.zeros((20,20,3)), engine, source)
        engine.assert_not_called()
        self.assertEqual([r[1]for r in rows], [r[1]for r in source])
        self.assertEqual(audit, [])

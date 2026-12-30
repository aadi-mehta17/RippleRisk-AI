import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from src.financial_features import latest_features,load_records


class FinancialFeatureTests(unittest.TestCase):
    def fixture(self,folder,unit='INR_hundreds'):
        path=Path(folder)/'features.csv'
        row={'ISIN':'INE374J01020','Company':'Woodsvilla Ltd','PeriodEnd':'2026-03-31','KnownAt':'2026-12-29T14:00:00+00:00',
             'Metric':'cash_and_cash_equivalents','ReportedValue':'42,488.30','ReportedUnit':unit,
             'Source':'https://issuer.test/annual.pdf','Page':'44','ReviewStatus':'manual_verified','Basis':'standalone'}
        with path.open('w',newline='')as file:
            writer=csv.DictWriter(file,fieldnames=row);writer.writeheader();writer.writerow(row)
        return path

    def test_indian_grouping_and_unit_multiplier_are_explicit(self):
        with TemporaryDirectory()as folder:
            row=load_records(self.fixture(folder))[0]
            self.assertEqual(row['value_inr'],'4248830.00')

    def test_reviewed_current_filings_cannot_enter_earlier_backtests(self):
        with TemporaryDirectory()as folder:
            path=self.fixture(folder)
            self.assertEqual(latest_features('2025-12-31T23:59:59Z',path),{})
            current=latest_features('2026-12-30T00:00:00Z',path)['INE374J01020']
            self.assertIn('cash_and_cash_equivalents',current)
            self.assertNotIn('total_debt',current)
            self.assertNotIn('total_equity',current)

    def test_unknown_units_are_not_assumed_to_be_rupees(self):
        with TemporaryDirectory()as folder:
            with self.assertRaises(ValueError):load_records(self.fixture(folder,'unknown'))

    def test_ocr_or_locale_punctuation_is_not_silently_repaired(self):
        with TemporaryDirectory()as folder:
            path=self.fixture(folder)
            with path.open(newline='')as file:rows=list(csv.DictReader(file))
            rows[0]['ReportedValue']='1.234,56'
            with path.open('w',newline='')as file:
                writer=csv.DictWriter(file,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
            with self.assertRaises(ValueError):load_records(path)

    def test_standalone_and_consolidated_never_overwrite_each_other(self):
        with TemporaryDirectory()as folder:
            path=self.fixture(folder)
            with path.open(newline='')as f:rows=list(csv.DictReader(f))
            rows.append(dict(rows[0],Basis='consolidated',ReportedValue='99.00'))
            with path.open('w',newline='')as f:
                writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
            self.assertEqual(len(load_records(path)),2)
            self.assertEqual(latest_features('2026-12-30T00:00:00Z',path)['INE374J01020']['cash_and_cash_equivalents']['value_inr'],'4248830.00')
            self.assertEqual(latest_features('2026-12-30T00:00:00Z',path,basis='consolidated')['INE374J01020']['cash_and_cash_equivalents']['value_inr'],'9900.00')

    def test_missing_statement_basis_is_rejected(self):
        with TemporaryDirectory()as folder:
            path=self.fixture(folder)
            with path.open(newline='')as f:rows=list(csv.DictReader(f))
            rows[0].pop('Basis')
            with path.open('w',newline='')as f:
                writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
            with self.assertRaises(ValueError):load_records(path)

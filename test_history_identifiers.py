from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import pandas as pd
from scripts.audit_history_identifiers import inspect


class HistoryIdentifierTests(unittest.TestCase):
    def directory(self,status='Active'):
        return pd.DataFrame([{'ISIN':'INE000000001','Company':'Example Ltd','BSE':'500001','BSE_group':'XT','BSE_status':status,'Active':'True','Type':'Company security','PriceDays':'0'}])

    def scan(self,rows,status='Active'):
        with TemporaryDirectory()as folder:
            path=Path(folder)/'2026-12-30-BSE.csv.gz'
            pd.DataFrame(rows,columns=['TradDt','FinInstrmId','ISIN','ClsPric','TtlTradgVol','TckrSymb']).to_csv(path,index=False)
            d=self.directory(status);before=d.copy(deep=True);result=inspect(d,[path]);pd.testing.assert_frame_equal(d,before)
            return result

    def test_other_isin_is_a_candidate_and_never_auto_attached(self):
        rows,candidates,_=self.scan([['2026-12-30','500001','INE999999999',10,100,'OLD']])
        self.assertEqual(rows[0]['positive_current_isin_rows'],0)
        self.assertEqual(candidates[0]['positive_volume_rows'],1)
        self.assertIn('evidence required',candidates[0]['mapping_status'])

    def test_current_isin_positive_rows_are_flagged_for_ingestion_review(self):
        rows,_,_=self.scan([['2026-12-30','500001','INE000000001',10,100,'EXAMPLE']])
        self.assertEqual(rows[0]['positive_current_isin_rows'],1)

    def test_cached_status_conflict_and_zero_volume_do_not_create_prices(self):
        rows,candidates,_=self.scan([['2026-12-30','500001','',10,0,'EXAMPLE']],status='Active / Suspended')
        self.assertTrue(rows[0]['cached_reference_conflict'])
        self.assertEqual(rows[0]['code_positive_volume_rows'],0)
        self.assertEqual(candidates[0]['raw_isin'],'')
        self.assertEqual(rows[0]['positive_current_isin_rows'],0)

import json,unittest
import pandas as pd
from scripts.audit_missing_history_sources import reconcile


class MissingHistorySourceTests(unittest.TestCase):
    def directory(self):
        return pd.DataFrame([{'ISIN':'ONE','Active':'True','Type':'Company security','PriceDays':'0'},
                             {'ISIN':'TWO','Active':'True','Type':'Company security','PriceDays':'0'},
                             {'ISIN':'OLD','Active':'False','Type':'Company security','PriceDays':'0'}])

    def test_only_aggregate_statuses_not_prices_or_extra_private_columns(self):
        audit=pd.DataFrame([{'isin':'ONE','venue':'BSE','status':'quote','price':'987654.123','owner_email':'private@example.test'}])
        result=reconcile(self.directory(),audit);encoded=json.dumps(result)
        self.assertEqual(result['missing_history_equities'],2)
        self.assertEqual(result['cached_diagnostic_counts']['cached positive quote diagnostic'],1)
        self.assertEqual(result['cached_diagnostic_counts']['not in cached diagnostic'],1)
        self.assertNotIn('987654.123',encoded);self.assertNotIn('private@example.test',encoded)

    def test_duplicates_cannot_double_count_and_nse_is_separate(self):
        audit=pd.DataFrame([{'isin':'ONE','venue':'NSE','status':'quote'},{'isin':'ONE','venue':'BSE','status':'no provider instrument'}])
        result=reconcile(self.directory(),audit)
        self.assertEqual(result['cached_diagnostic_counts']['cached positive quote diagnostic'],0)
        with self.assertRaises(ValueError):reconcile(self.directory(),pd.concat([audit,audit[audit.venue.eq('BSE')]]))

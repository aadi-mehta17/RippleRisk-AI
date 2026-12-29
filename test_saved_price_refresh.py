from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from src import saved_price_refresh as prices


class SavedPriceRefreshTests(unittest.TestCase):
    def test_cutoff_uses_ist_and_skips_weekends_without_inventing_holidays(self):
        self.assertEqual(str(prices.target_day(datetime(2026,12,29,13,29,tzinfo=timezone.utc))),'2026-12-28')
        self.assertEqual(str(prices.target_day(datetime(2026,12,29,13,30,tzinfo=timezone.utc))),'2026-12-29')
        self.assertEqual(str(prices.target_day(datetime(2026,12,28,8,tzinfo=timezone.utc))),'2026-12-25')

    def fixture(self,folder,new_archive=False):
        root=Path(folder);data=root/'data';daily=data/'daily';daily.mkdir(parents=True)
        current={'active':1,'venue_end':{'NSE':'2026-12-28','BSE':'2026-12-28'},'sessions':{'NSE':1,'BSE':1}}
        for name in prices.OUTPUTS:(data/name).write_text('old '+name)
        (data/'coverage.json').write_text(json.dumps(current))
        (data/'directory.csv').write_text('ISIN,Company,Sector,SectorSource\nINE000000001,Example,Textiles,Issuer review\n')
        for venue in ['NSE','BSE']:
            (daily/f'2026-12-28-{venue}.csv.gz').touch()
            if new_archive:(daily/f'2026-12-29-{venue}.csv.gz').touch()
        database=root/'retained-accounts.sqlite3';database.touch()
        return data,daily,database,current

    def test_missing_source_reports_actual_dates_without_claiming_success(self):
        with TemporaryDirectory()as folder:
            data,daily,db,_=self.fixture(folder)
            denied={'downloaded':[],'attempts':[{'venue':'BSE','http_status':403,'result':'source_unavailable'}]}
            with patch.multiple(prices,DATA=data,DAILY=daily,DB=db),patch.object(prices,'fetch_dates',return_value=denied),patch.object(prices,'publish')as publish,patch.object(prices,'initialize')as initialize:
                result=prices.refresh(now=datetime(2026,12,29,15,tzinfo=timezone.utc))
            self.assertEqual(result['status'],'waiting_for_source')
            self.assertEqual(result['venue_end']['NSE'],'2026-12-28')
            self.assertEqual(result['fetch'],denied)
            publish.assert_not_called();initialize.assert_not_called()

    def test_new_archives_rebuild_prices_using_existing_reviewed_directory(self):
        with TemporaryDirectory()as folder:
            data,daily,db,current=self.fixture(folder,True)
            def publish(frame,stage):
                self.assertEqual(frame.Sector.iloc[0],'Textiles')
                self.assertEqual(frame.SectorSource.iloc[0],'Issuer review')
                current['venue_end']={'NSE':'2026-12-29','BSE':'2026-12-29'}
                (data/'coverage.json').write_text(json.dumps(current))
            with patch.multiple(prices,DATA=data,DAILY=daily,DB=db),patch.object(prices,'publish',side_effect=publish),patch.object(prices,'initialize')as initialize:
                result=prices.refresh(fetch_prices=False,now=datetime(2026,12,29,15,tzinfo=timezone.utc))
            self.assertTrue(result['changed']);self.assertEqual(result['status'],'current')
            initialize.assert_called_once()

    def test_failed_database_import_restores_every_market_file(self):
        with TemporaryDirectory()as folder:
            data,daily,db,_=self.fixture(folder,True)
            before={name:(data/name).read_bytes()for name in prices.OUTPUTS}
            def publish(frame,stage):
                (stage/'previous').mkdir()
                for name in prices.OUTPUTS:
                    shutil.copy2(data/name,stage/'previous'/name)
                    (data/name).write_text('replacement '+name)
            with patch.multiple(prices,DATA=data,DAILY=daily,DB=db),patch.object(prices,'publish',side_effect=publish),patch.object(prices,'initialize',side_effect=RuntimeError('Import failed')):
                with self.assertRaises(RuntimeError):prices.refresh(fetch_prices=False)
            self.assertEqual({name:(data/name).read_bytes()for name in prices.OUTPUTS},before)

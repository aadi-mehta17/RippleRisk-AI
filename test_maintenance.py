"""Regression checks for scheduled dependency checks and Git synchronization."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from datetime import date
import gzip

from src.calendar_refresh import request_calendar
from src.bse_sectors import collect
from src.daily import fetch_dates, retry_paired_gaps
from src.maintenance_sync import allowed, git, pull_cloud, sync, validate_daily_file
from src.cloud_maintenance import apply_verified_bse
from src.refresh import market_lock
from src.storage import ROOT


class MaintenanceTests(TestCase):
    def test_git_sync_only_generated_files(self):
        (ROOT/".local").mkdir(exist_ok=True)
        with TemporaryDirectory(dir=ROOT/".local") as folder:
            base=Path(folder); remote=base/"remote.git"; local=base/"local"
            git(base,"init","--bare",str(remote))
            git(base,"init","-b","main",str(local))
            git(local,"config","user.name","Test")
            git(local,"config","user.email","test@example.invalid")
            git(local,"remote","add","origin",str(remote))
            (local/"README.md").write_text("Project\n")
            git(local,"add","README.md")
            git(local,"commit","-m","Initial")
            git(local,"push","-u","origin","main")
            expected=git(local,"remote","get-url","--push","origin").strip()
            (local/"documentation").mkdir(); report=local/"documentation/maintenance-status.json"
            report.write_text('{"active": 5}\n')
            (local/"README.md").write_text("Unpublished edit\n")
            self.assertIn("unrelated",sync(local,expected))
            git(local,"checkout","--","README.md")
            self.assertIn("complete",sync(local,expected))
            self.assertEqual(git(local,"rev-parse","HEAD"),git(local,"rev-parse","origin/main"))
            self.assertEqual(git(local,"status","--porcelain"),"")
            self.assertFalse(allowed(".local/ripple.sqlite3"))
            self.assertFalse(allowed("src/api.py"))
            self.assertTrue(allowed("documentation/broker-audit-cloud-status.json"))
            other=base/"collaborator"
            git(base,"clone","--branch","main",str(remote),str(other))
            git(other,"config","user.name","Collaborator");git(other,"config","user.email","collaborator@example.invalid")
            (other/"documentation/maintenance-status.json").write_text('{"active": 7}\n')
            git(other,"add","documentation/maintenance-status.json");git(other,"commit","-m","chore(data): automated maintenance cloud");git(other,"push","origin","main")
            self.assertEqual(pull_cloud(local,expected),"Cloud data fast-forwarded")
            self.assertIn('7',report.read_text())
            (other/"README.md").write_text("Collaborator work\n")
            git(other,"add","README.md");git(other,"commit","-m","Collaborator update");git(other,"push","origin","main")
            report.write_text('{"active": 6}\n')
            self.assertIn("collaborators updated",sync(local,expected))
            self.assertEqual(git(local,"rev-parse","origin/main"),git(other,"rev-parse","HEAD"))
            self.assertNotEqual(git(local,"rev-parse","HEAD"),git(other,"rev-parse","HEAD"))

    def test_blocked_calendar_does_not_import(self):
        response=Mock(status_code=403)
        with patch("src.calendar_refresh.requests.get",return_value=response),patch("src.calendar_refresh.save_export") as save:
            ok,message=request_calendar("BSE",date(2026,12,1),date(2026,12,31),Path("."))
        self.assertFalse(ok);self.assertIn("403",message);save.assert_not_called()

    def test_paired_archive_retry_only_missing_dates(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)
            for name in ("2026-12-23-NSE.csv.gz","2026-12-23-BSE.csv.gz","2026-12-24-NSE.csv.gz"):
                (path/name).touch()
            with patch("src.daily.DAILY",path),patch("src.daily.fetch_dates") as fetch:
                retry_paired_gaps()
                self.assertEqual(fetch.call_args.args[0],[date(2026,12,24)])

    def test_sector_review_rotates_after_source_denial(self):
        with TemporaryDirectory() as folder:
            root=Path(folder); directory=root/"directory.csv"; target=root/"review.csv"; attempts=root/"attempts.json"
            directory.write_text("ISIN,BSE,Active,Type,SectorSource,Company\n"
                                 "INE000000001,500001,True,Company security,provisional,First\n"
                                 "INE000000002,500002,True,Company security,provisional,Second\n")
            with patch("src.bse_sectors.requests.Session") as session,patch("src.bse_sectors.sleep"):
                get=session.return_value.__enter__.return_value.get
                get.return_value=Mock(status_code=403)
                collect(directory,target,limit=1,attempts_path=attempts)
                collect(directory,target,limit=1,attempts_path=attempts)
            self.assertEqual([call.kwargs["params"]["scripcode"] for call in get.call_args_list],["500001","500002"])

    def test_market_lock_released_after_operation(self):
        with TemporaryDirectory() as folder,patch("src.refresh.DATA",Path(folder)/"data"):
            with market_lock():
                with self.assertRaises(RuntimeError):
                    with market_lock():
                        self.fail("Concurrent market update acquired the lock")
            with market_lock():
                pass

    def test_generated_archive_validation(self):
        with TemporaryDirectory() as folder:
            root=Path(folder); (root/"data/daily").mkdir(parents=True)
            path="data/daily/2026-12-24-NSE.csv.gz"
            header="TradDt,ISIN,TckrSymb,SctySrs,FinInstrmId,ClsPric,TtlTradgVol,Exchange\n"
            with gzip.open(root/path,"wt",encoding="utf-8") as file:
                file.write(header+"2026-12-24,INE000000001,AAA,EQ,1,10,100,NSE\n"*100)
            self.assertTrue(validate_daily_file(root,path))
            with gzip.open(root/path,"wt",encoding="utf-8") as file:
                file.write(header+"2026-12-24,INE000000001,AAA,EQ,1,10,100,BSE\n"*100)
            self.assertFalse(validate_daily_file(root,path))

    def test_cloud_sector_review_exact_match(self):
        import pandas as pd
        with TemporaryDirectory() as folder:
            path=Path(folder)/"review.csv"
            path.write_text("ISIN,BSE,Sector,Industry,Evidence\nINE000000001,500001,Finance,Lending,https://api.bseindia.com/example\n")
            frame=pd.DataFrame([{"ISIN":"INE000000001","BSE":"500001","Sector":"Services","Industry":"","SectorSource":"provisional","Evidence":""},
                                {"ISIN":"INE000000002","BSE":"500001","Sector":"Services","Industry":"","SectorSource":"provisional","Evidence":""}])
            self.assertEqual(apply_verified_bse(frame,path),1)
            self.assertEqual(frame.loc[0,"SectorSource"],"BSE · ISIN")
            self.assertEqual(frame.loc[1,"SectorSource"],"provisional")

    def test_denied_archive_source_is_not_repeated(self):
        with TemporaryDirectory() as folder,patch("src.daily.DAILY",Path(folder)),patch("src.daily.requests.Session") as session,patch("src.daily.time.sleep"):
            get=session.return_value.__enter__.return_value.get
            get.return_value=Mock(status_code=403)
            fetch_dates([date(2026,12,24),date(2026,12,23)])
            self.assertEqual(get.call_count,2)

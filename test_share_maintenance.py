from contextlib import closing
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
import zipfile

import pandas as pd
from fastapi.testclient import TestClient
from src.api import create_app
from src.accounts import ATTEMPTS
from src import share_maintenance as share


def git(root, *args):
    env={k:v for k,v in os.environ.items() if not k.startswith('RR_') and k not in {'GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','RIPPLERISK_API_TOKEN'}}
    env.update(GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    result=subprocess.run(['git', '-C', str(root), *args], cwd=root, env=env, capture_output=True, timeout=60)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors='replace'))
    return result.stdout


class SharedMaintenanceTests(TestCase):
    def fixture(self, folder):
        source, target = Path(folder)/'source', Path(folder)/'public'
        source.mkdir(); target.mkdir(); (target/'.local').mkdir()
        (target/'.local'/share.MARKER).write_text('{"accounts":"public-only"}')
        (source/'data').mkdir(); (source/'models').mkdir(); (source/'.local').mkdir()
        for name in share.FILES:
            (source/'data'/name).write_text('fixture')
        (source/'data/coverage.json').write_text('{"active":1}')
        pd.DataFrame([{'Active':'True','Type':'Company security'}]).to_csv(source/'data/directory.csv',index=False)
        pd.DataFrame([{'ISIN':'INE002A01018','Exchange':'NSE','TradDt':'2026-01-01','ClsPric':100}]).to_parquet(source/'data/closes.parquet')
        (source/'models/model.json').write_text('{"test":1}')
        (source/'.local/private-secret').write_text('never-copy')
        git(source,'init','-b','main')
        git(source,'config','user.name','Fixture'); git(source,'config','user.email','fixture@example.test')
        git(source,'remote','add','origin',share.REMOTE+'.git')
        git(source,'add','.'); git(source,'commit','-m','Fixture')
        database = target/'.local/ripple.sqlite3'
        with closing(sqlite3.connect(database)) as db, db:
            db.execute('CREATE TABLE accounts(email TEXT)')
            db.execute("INSERT INTO accounts VALUES('public@example.test')")
        return source, target

    def test_only_committed_public_data_is_synced_and_accounts_survive(self):
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            result=share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            self.assertGreater(result['changed_files'],0)
            self.assertTrue(result['source_snapshot_changed'])
            self.assertFalse((target/'.local/private-secret').exists())
            with closing(sqlite3.connect(target/'.local/ripple.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT email FROM accounts').fetchall(),[('public@example.test',)])
            (source/'data/coverage.json').write_text('{"active":999}')  # Uncommitted edits are excluded.
            second=share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            self.assertEqual(second['changed_files'],0)
            self.assertFalse(second['source_snapshot_changed'])
            self.assertEqual(json.loads((target/'data/coverage.json').read_text())['active'],1)

    def test_new_committed_snapshot_is_detected_when_release_already_copied_files(self):
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            (source/'models/model.json').write_text('{"test":2}')
            git(source,'add','.');git(source,'commit','-m','New snapshot')
            (target/'models/model.json').write_text('{"test":2}')
            result=share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            self.assertEqual(result['changed_files'],0)
            self.assertTrue(result['source_snapshot_changed'])
            repeated=share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            self.assertFalse(repeated['source_snapshot_changed'])

    def test_failed_database_refresh_rolls_back_files_and_keeps_accounts(self):
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            old=(target/'models/model.json').read_bytes()
            (source/'models/model.json').write_text('{"test":2}')
            git(source,'add','.'); git(source,'commit','-m','Changed model')
            with self.assertRaises(RuntimeError):
                share.sync_public_files(source,target,fetch=False,initialize_db=Mock(side_effect=RuntimeError('Failed')))
            self.assertEqual((target/'models/model.json').read_bytes(),old)
            with closing(sqlite3.connect(target/'.local/ripple.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM accounts').fetchone()[0],1)

    def test_invalid_prices_and_duplicates_are_rejected_before_publication(self):
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            row={'ISIN':'INE002A01018','Exchange':'NSE','TradDt':'2026-01-01','ClsPric':-1}
            pd.DataFrame([row]).to_parquet(source/'data/closes.parquet')
            with self.assertRaises(ValueError): share.validate(source)
            row['ClsPric']=100
            pd.DataFrame([row,row]).to_parquet(source/'data/closes.parquet')
            with self.assertRaises(ValueError): share.validate(source)

    def test_archive_traversal_and_source_instance_mixup_are_rejected(self):
        self.assertFalse(share.allowed('../data/coverage.json'))
        self.assertFalse(share.allowed('data/../../.local/accounts.sqlite3'))
        self.assertFalse(share.allowed('C:/data/coverage.json'))
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            with self.assertRaises(ValueError): share.sync_public_files(source,source,fetch=False)
            payload=io.BytesIO()
            with zipfile.ZipFile(payload,'w') as archive: archive.writestr('../outside','no')
            original=share.git
            def altered(root,*args):
                return payload.getvalue() if args[0]=='archive' else original(root,*args)
            with patch.object(share,'git',side_effect=altered),self.assertRaises(ValueError):
                share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            self.assertFalse((target/'outside').exists())

    def test_public_backups_restore_account_rows_without_private_workspace(self):
        with TemporaryDirectory() as folder:
            _,target=self.fixture(folder)
            self.assertEqual(share.backup_public(target),1)
            copies=list((target/'.local/backups').rglob('*.sqlite3'))
            self.assertEqual(len(copies),1)
            restored=target/'.local/restored.sqlite3'
            with closing(sqlite3.connect(copies[0])) as source,closing(sqlite3.connect(restored)) as dest:
                source.backup(dest)
                self.assertEqual(dest.execute('PRAGMA quick_check').fetchone()[0],'ok')
                self.assertEqual(dest.execute('SELECT email FROM accounts').fetchone()[0],'public@example.test')

    def test_git_reads_ignore_unrelated_repository_environment(self):
        with TemporaryDirectory() as folder:
            source,_=self.fixture(folder)
            with patch.dict(os.environ,{'GIT_DIR':'missing-repository','GIT_WORK_TREE':'missing-tree','GIT_INDEX_FILE':'missing-index','RR_SMTP_PASSWORD':'not-for-git'}):
                self.assertEqual(share.git(source,'rev-parse','--show-toplevel').decode().strip().replace('\\','/'),str(source).replace('\\','/'))

    def test_refresh_failure_is_reported_without_exposing_exception_or_credentials(self):
        with TemporaryDirectory() as folder:
            _,target=self.fixture(folder)
            with patch.object(share,'sync_public_files',side_effect=RuntimeError('secret-token-not-for-output')):
                report=share.run_cycle(Path(folder)/'source',target)
            self.assertEqual(report['status'],'failed')
            self.assertNotIn('secret-token',json.dumps(report))

    def test_older_market_dates_are_not_published(self):
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            (target/'data/coverage.json').write_text('{"active":1,"venue_end":{"NSE":"2026-01-02"}}')
            (source/'data/coverage.json').write_text('{"active":1,"venue_end":{"NSE":"2026-01-01"}}')
            git(source,'add','.'); git(source,'commit','-m','Older snapshot')
            with self.assertRaises(ValueError):
                share.sync_public_files(source,target,fetch=False,initialize_db=Mock())
            self.assertEqual(json.loads((target/'data/coverage.json').read_text())['venue_end']['NSE'],'2026-01-02')

    def test_official_price_refresh_still_runs_when_git_snapshot_is_older(self):
        with TemporaryDirectory()as folder:
            source,target=self.fixture(folder)
            share.write_json(target/'.local'/share.STATUS,{'last_success':'earlier','steps':{'prospective':'ok','rag':'ok'}})
            calls=[]
            def job(args,**kwargs):
                calls.append(args)
                if 'src.saved_price_refresh'in args:
                    share.write_json(target/'.local/saved-price-refresh.json',{'venue_end':{'NSE':'2026-01-02','BSE':'2026-01-02'},'status':'current','changed':True})
                return Mock(returncode=0)
            with patch.object(share,'sync_public_files',side_effect=share.UpstreamSnapshotBehind('Older data')),patch.object(share.subprocess,'run',side_effect=job):
                report=share.run_cycle(source,target)
            self.assertEqual(report['status'],'ok')
            self.assertEqual(report['source_sync'],'upstream_behind_local_closes')
            self.assertEqual(report['price_dates']['NSE'],'2026-01-02')
            self.assertTrue(any('src.prospective_suppliers'in call for call in calls))

    def test_unchanged_git_does_not_skip_price_source_check(self):
        with TemporaryDirectory()as folder:
            source,target=self.fixture(folder)
            share.write_json(target/'.local'/share.STATUS,{'last_success':'earlier','source_snapshot_changed':True,'price_dates':{'NSE':'2026-01-01','BSE':'2026-01-01'},'steps':{'saved_prices':'ok','prospective':'ok','rag':'ok'}})
            def job(args,**kwargs):
                share.write_json(target/'.local/saved-price-refresh.json',{'venue_end':{'NSE':'2026-01-01','BSE':'2026-01-01'},'status':'waiting_for_source','changed':False})
                return Mock(returncode=0)
            with patch.object(share,'sync_public_files',return_value={'changed_files':0}),patch.object(share.subprocess,'run',side_effect=job)as run:
                report=share.run_cycle(source,target)
            self.assertEqual(run.call_count,1)
            self.assertIn('src.saved_price_refresh',run.call_args.args[0])
            self.assertEqual(report['status'],'partial')
            self.assertEqual(report['price_refresh_status'],'waiting_for_source')

    def test_new_snapshot_already_copied_by_release_still_runs_dependent_jobs(self):
        with TemporaryDirectory()as folder:
            source,target=self.fixture(folder)
            share.write_json(target/'.local'/share.STATUS,{'last_success':'earlier',
                'price_dates':{'NSE':'2026-01-01','BSE':'2026-01-01'},
                'steps':{'saved_prices':'ok','prospective':'ok','rag':'ok'}})
            def job(args,**kwargs):
                if 'src.saved_price_refresh'in args:
                    share.write_json(target/'.local/saved-price-refresh.json',{
                        'venue_end':{'NSE':'2026-01-01','BSE':'2026-01-01'},'status':'current','changed':False})
                return Mock(returncode=0)
            with patch.object(share,'sync_public_files',return_value={
                    'changed_files':0,'source_snapshot_changed':True}),patch.object(
                    share.subprocess,'run',side_effect=job)as run:
                report=share.run_cycle(source,target)
            calls=[call.args[0]for call in run.call_args_list]
            self.assertTrue(any('src.prospective_suppliers'in call for call in calls))
            self.assertTrue(any('scripts/index_supplier_documents.py'in call for call in calls))
            self.assertEqual(report['status'],'ok')

    def test_git_outage_does_not_block_independent_exchange_refresh(self):
        with TemporaryDirectory()as folder:
            source,target=self.fixture(folder)
            def job(args,**kwargs):
                if 'src.saved_price_refresh'in args:
                    share.write_json(target/'.local/saved-price-refresh.json',{'venue_end':{'NSE':'2026-01-02','BSE':'2026-01-02'},'status':'current','changed':True})
                return Mock(returncode=0)
            with patch.object(share,'sync_public_files',side_effect=RuntimeError('private-error-text')),patch.object(share.subprocess,'run',side_effect=job):
                report=share.run_cycle(source,target)
            self.assertEqual(report['status'],'failed')
            self.assertEqual(report['price_refresh_status'],'current')
            self.assertEqual(report['price_dates']['BSE'],'2026-01-02')
            self.assertNotIn('private-error-text',json.dumps(report))

    def test_overlapping_refresh_does_not_overwrite_current_status(self):
        from src.refresh import market_lock
        with TemporaryDirectory() as folder:
            source,target=self.fixture(folder)
            share.write_json(target/'.local'/share.STATUS,{'status':'running','checked_at':'earlier'})
            with market_lock(target/'.local/share-refresh.lock'):
                self.assertEqual(share.run_cycle(source,target)['checked_at'],'earlier')

    def test_password_account_and_saved_workspace_survive_app_restart(self):
        ATTEMPTS.clear()
        self.addCleanup(ATTEMPTS.clear)
        with TemporaryDirectory() as folder,patch('src.api.initialize'):
            path=Path(folder)/'public.sqlite3'
            credentials={'email':'persistent@example.test','password':'PersistentPassword2026!'}
            headers={'Origin':'http://testserver'}
            with TestClient(create_app(path,accounts=True)) as first:
                owner=first.post('/api/auth/register',json=credentials,headers=headers).json()['id']
                body={'owner':owner,'revision':0,'profile':'Public investor','dark':False,'format':'PDF','enabledAlerts':{'high':True,'watch':True,'info':True},'portfolios':[{'id':'core','name':'Keep me','market':'exchange','holdings':[]}],'watchlists':[]}
                self.assertEqual(first.put('/api/auth/workspace',json=body,headers=headers).status_code,200)
            with TestClient(create_app(path,accounts=True)) as restarted:
                self.assertEqual(restarted.post('/api/auth/login',json=credentials,headers=headers).status_code,200)
                saved=restarted.get('/api/auth/workspace').json()
                self.assertEqual(saved['owner'],owner)
                self.assertEqual(saved['state']['portfolios'][0]['name'],'Keep me')

"""Refresh official saved closes without changing reviewed issuer classifications."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import pandas as pd
from .daily import DATA, DAILY, fetch_dates
from .refresh import market_lock, publish, OUTPUTS
from .storage import DB, initialize


def target_day(now=None):
    local=(now or datetime.now(timezone.utc)).astimezone(timezone(timedelta(hours=5,minutes=30)))
    day=(local-timedelta(hours=19)).date()
    while day.weekday()>4:day-=timedelta(days=1)
    return day


def refresh(fetch_prices=True, now=None):
    target=target_day(now)
    with market_lock():
        previous=json.loads((DATA/'coverage.json').read_text(encoding='utf-8'))
        requested=[target-timedelta(days=n)for n in range(10)
                   if (target-timedelta(days=n)).weekday()<5 and
                   any(str(target-timedelta(days=n))>day for day in previous['venue_end'].values())]
        fetched=fetch_dates(requested) if fetch_prices and requested else {'downloaded':[],'attempts':[]}
        archive_dates={venue:{p.name[:10]for p in DAILY.glob(f'????-??-??-{venue}.csv.gz')} for venue in ('NSE','BSE')}
        changed=any(len(days)>previous['sessions'].get(venue,0) or
                    max(days,default='')>previous['venue_end'].get(venue,'')
                    for venue,days in archive_dates.items())
        if changed:
            directory=pd.read_csv(DATA/'directory.csv',dtype=str,keep_default_na=False)
            # Preserve existing source-reviewed sector and security-type decisions.
            with TemporaryDirectory(prefix='saved-price-stage-',dir=DATA)as folder:
                stage=Path(folder)
                publish(directory,stage)
                try:
                    if DB.exists():initialize()
                except BaseException:
                    # SQLite's market rebuild is transactional; restore the matching
                    # file snapshot if it fails. Account tables are never replaced.
                    for name in OUTPUTS:shutil.copy2(stage/'previous'/name,DATA/name)
                    raise
        current=json.loads((DATA/'coverage.json').read_text(encoding='utf-8'))
        report={'checked_at':datetime.now(timezone.utc).isoformat(),
                'source':'official exchange end-of-day archives; not a live quote feed',
                'target_day':str(target),'target_convention':'Latest weekday after 19:00 IST; exchange holidays are not inferred',
                'venue_end':current['venue_end'],'changed':changed,
                'status':'current' if all(day>=str(target) for day in current['venue_end'].values()) else 'waiting_for_source',
                'fetch':fetched}
        status=DATA.parent/'.local/saved-price-refresh.json'
        status.parent.mkdir(parents=True,exist_ok=True)
        staged=status.with_suffix('.tmp')
        staged.write_text(json.dumps(report,indent=2),encoding='utf-8');staged.replace(status)
        return report


if __name__=='__main__':
    print(json.dumps(refresh(),indent=2))

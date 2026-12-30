"""Manually reviewed financial disclosures with explicit units and knowledge dates.

The review date is a conservative availability bound, not an inferred filing
publication date. These records are not automatically added to frozen models.
"""
import csv
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation
from pathlib import Path
import re

SOURCE=Path(__file__).resolve().parents[1]/'data/reviewed_financial_features.csv'
UNITS={'INR':Decimal(1),'INR_hundreds':Decimal(100),'INR_lakhs':Decimal(100000)}
BASES={'standalone','consolidated'}
MONEY={'cash_and_cash_equivalents','total_assets','total_equity'}


def timestamp(value):
    result=datetime.fromisoformat(value.replace('Z','+00:00'))
    if result.tzinfo is None:raise ValueError('A timezone-aware knowledge timestamp is required')
    return result.astimezone(timezone.utc)


def load_records(path=SOURCE):
    with Path(path).open(encoding='utf-8-sig',newline='')as file:rows=list(csv.DictReader(file))
    result=[];seen=set()
    for row in rows:
        if not re.fullmatch(r'IN[A-Z0-9]{9}[0-9]',row['ISIN']) or row['ReviewStatus']!='manual_verified':
            raise ValueError('Reviewed exact-ISIN records are required')
        period=date.fromisoformat(row['PeriodEnd']);known=timestamp(row['KnownAt'])
        if row.get('Basis') not in BASES:
            raise ValueError('Explicit standalone or consolidated basis is required')
        if known.date()<period or not row['Source'].startswith('https://') or int(row['Page'])<1:
            raise ValueError('Invalid period, source or knowledge boundary')
        key=(row['ISIN'],row['Basis'],row['Metric'],period,known)
        if key in seen:raise ValueError('Duplicate financial disclosure')
        seen.add(key)
        if row['Metric']in MONEY:
            if row['ReportedUnit']not in UNITS:raise ValueError('Unsupported monetary unit')
            number=row['ReportedValue']
            formats=[r'[+-]?\d+(?:\.\d+)?',r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',r'[+-]?\d{1,2}(?:,\d{2})*,\d{3}(?:\.\d+)?']
            if not any(re.fullmatch(pattern,number)for pattern in formats):
                raise ValueError('Ambiguous monetary punctuation requires source review')
            try:amount=Decimal(row['ReportedValue'].replace(',',''))*UNITS[row['ReportedUnit']]
            except InvalidOperation as error:raise ValueError('Invalid reported amount')from error
            if not amount.is_finite():raise ValueError('Non-finite reported amount')
            value=str(amount)
        elif row['Metric']=='reported_no_borrowings_during_year':
            if row['ReportedUnit']!='boolean' or row['ReportedValue']not in {'true','false'}:raise ValueError('Invalid explicit borrowing disclosure')
            value=row['ReportedValue']=='true'
        else:raise ValueError('Unsupported reviewed metric')
        result.append({**row,'value_inr':value if row['Metric']in MONEY else None,
                       'disclosure_value':value,'known_at':known.isoformat()})
    return result


def latest_features(as_of,path=SOURCE,*,basis='standalone'):
    if basis not in BASES:raise ValueError('Unsupported financial-statement basis')
    cutoff=timestamp(as_of);selected={}
    for row in load_records(path):
        if timestamp(row['KnownAt'])>cutoff or row['Basis']!=basis:continue
        key=(row['ISIN'],row['Metric'])
        previous=selected.get(key)
        if previous is None or (date.fromisoformat(row['PeriodEnd']),timestamp(row['KnownAt']))>(date.fromisoformat(previous['PeriodEnd']),timestamp(previous['KnownAt'])):selected[key]=row
    # Absent metrics stay absent; in particular, a narrative about borrowing
    # activity is never converted into an unreported total-debt balance.
    grouped={}
    for (isin,metric),row in selected.items():grouped.setdefault(isin,{})[metric]=row
    return grouped

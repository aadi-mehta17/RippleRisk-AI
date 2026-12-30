"""Frozen recall-only manufacturer transfer; never trains the deployed model."""
from pathlib import Path
import hashlib
from importlib.metadata import version
import json
import sys
import warnings

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from compare_disruptions import event_rows
from src.model_validation import check_temporal_split, event_comparison, shifted_event_date


def features(frame):
    result = frame[['relative_return', 'volatility']].copy()
    result['production'] = (~frame.event.str.contains('recall|service', case=False)).astype(float)
    return result


def evaluate():
    target = ROOT/'documentation/toyota-recall-first-pass.json'
    if target.exists():
        raise FileExistsError('Preserve the frozen first pass; use a new protocol for further experiments')
    protocol_path = ROOT/'checks/toyota-recall-protocol.json'
    protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
    train = pd.read_csv(ROOT/'documentation/customer-share-predictions.csv')
    sessions = pd.read_csv(ROOT/'data/study_prices.csv', usecols=['Date']).Date.tolist()
    reports, outputs = {}, []
    for delay in (0, 1):
        specs = [(shifted_event_date(row['date'], sessions, delay), row['name'], set())
                 for row in protocol['events']]
        test = event_rows(specs, extra_symbols=('FIEMIND',))
        # event_rows' placeholder linked column must never be used as relationship evidence.
        test = test.drop(columns='linked')
        test['kind'] = 'recall'
        for day, group in test.groupby('date'):
            eligible = train[train.end.lt(day)]
            check_temporal_split(eligible, group)
            model = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', message="'C' was deprecated.*", category=FutureWarning)
                model.fit(features(eligible), eligible.outcome)
            test.loc[group.index, 'historical_rate'] = float(eligible.outcome.mean())
            test.loc[group.index, 'price_logit'] = model.predict_proba(features(group))[:, 1]
        windows = test.groupby('date').end.max().sort_index()
        if any(windows.iloc[i] >= windows.index[i+1] for i in range(len(windows)-1)):
            raise ValueError('Test windows overlap; preserve event independence policy')
        report = event_comparison(test, ['historical_rate', 'price_logit'])
        report['windows'] = windows.to_dict()
        reports[str(delay)] = report
        outputs.append(test.assign(delay_sessions=delay))
    paths = ['checks/toyota-recall-protocol.json', 'documentation/customer-share-predictions.csv',
             'data/study_prices.csv', 'data/extended_prices.csv', 'data/expanded.csv']
    result = {'protocol': protocol, 'alignments': reports, 'active_model_changed': False,
              'inputs_sha256': {path: hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in paths},
              'package_versions': {name: version(name) for name in ['numpy', 'pandas', 'scikit-learn']}}
    pd.concat(outputs, ignore_index=True).to_csv(ROOT/'documentation/toyota-recall-predictions.csv', index=False)
    target.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({delay: {'rows': report['rows'], 'events': report['events'],
                            'brier': report['event_weighted_brier']} for delay, report in reports.items()}, indent=2))


if __name__ == '__main__':
    evaluate()

"""Fixed issuer-transfer diagnostic; never changes active or frozen models."""
from pathlib import Path
import hashlib
import json
import sys
import warnings
from importlib.metadata import version
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.model_validation import check_temporal_split, event_comparison


def features(frame, linked):
    values = frame[['relative_return', 'volatility']].copy()
    values['production'] = (~frame.event.str.contains('recall|service', case=False)).astype(float)
    if linked:
        values['linked'] = frame.linked
    return values


def evaluate():
    training = pd.read_csv(ROOT / 'documentation/customer-share-predictions.csv')
    test = pd.read_csv(ROOT / 'documentation/gnn-transfer-predictions.csv')
    result = []
    audit = []
    for (day, supplier), group in test.groupby(['date', 'symbol'], sort=True):
        eligible = training[training.end.lt(day)]
        train = eligible[eligible.symbol.ne(supplier)]
        check_temporal_split(train, group)
        if supplier in set(train.symbol):
            raise ValueError('Held-out supplier entered training')
        out = group.copy()
        out['heldout_rate'] = float(train.outcome.mean())
        for name, linked in [('heldout_price', False), ('heldout_link', True)]:
            model = make_pipeline(StandardScaler(), LogisticRegression(C=1, max_iter=1000))
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', message="'C' was deprecated.*", category=FutureWarning)
                model.fit(features(train, linked), train.outcome)
            out[name] = model.predict_proba(features(group, linked))[:, 1]
        result.append(out)
        audit.append({'test_date': day, 'held_out_supplier': supplier,
                      'training_rows': len(train), 'excluded_rows': len(eligible)-len(train),
                      'latest_training_outcome_end': train.end.max(),
                      'supplier_absent_from_training': True})
    rows = pd.concat(result, ignore_index=True)
    report = event_comparison(rows, ['heldout_rate', 'heldout_price', 'heldout_link'], baseline='heldout_rate')
    original = event_comparison(rows, ['historical_rate', 'price_logit', 'link_logit'])
    report.update(protocol=json.loads((ROOT/'checks/supplier-holdout-protocol.json').read_text()),
                  original_training_event_weighted_brier=original['event_weighted_brier'],
                  distinct_test_suppliers=int(rows.symbol.nunique()), split_audit=audit,
                  package_versions={name: version(name) for name in ['numpy', 'pandas', 'scikit-learn']},
                  inputs_sha256={str(p): hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
                    ['checks/supplier-holdout-protocol.json', 'documentation/customer-share-predictions.csv',
                     'documentation/gnn-transfer-predictions.csv']}, active_model_changed=False)
    rows.to_csv(ROOT/'documentation/supplier-holdout-predictions.csv', index=False)
    (ROOT/'documentation/supplier-holdout-evaluation.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({key: report[key] for key in ['rows','events','distinct_test_suppliers',
                     'event_weighted_brier','by_kind_event_weighted_brier']}, indent=2))


if __name__ == '__main__':
    evaluate()

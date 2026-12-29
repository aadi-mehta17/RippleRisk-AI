"""Event-cluster diagnostics for already frozen binary-risk predictions."""
import itertools
import numpy as np
import pandas as pd

def shifted_event_date(anchor, sessions, offset):
    """Advance on observed benchmark sessions, never guessed weekdays."""
    if not isinstance(offset,int) or offset<0:
        raise ValueError('Offset must be a nonnegative number of sessions')
    available=sorted({str(day)for day in sessions if str(day)>=anchor})
    if len(available)<=offset:
        raise ValueError('Insufficient observed benchmark sessions')
    return available[offset]


def check_temporal_split(train, test):
    if train.empty or test.empty or not (train.end < test.date.min()).all():
        raise ValueError('Every training outcome must finish before the test event')
    if train.outcome.nunique() != 2:
        raise ValueError('Training requires both outcome classes')


def event_comparison(rows, predictions, baseline='historical_rate'):
    if rows.empty or rows.duplicated(['date', 'event', 'symbol']).any():
        raise ValueError('Expected unique supplier observations')
    if not rows.outcome.isin([0, 1]).all():
        raise ValueError('Binary outcomes are required')
    if rows.groupby('event').kind.nunique().gt(1).any():
        raise ValueError('An event cannot mix disruption types')
    values = rows[predictions].to_numpy(dtype=float)
    if not np.isfinite(values).all() or (values < 0).any() or (values > 1).any():
        raise ValueError('Predictions must be finite probabilities')
    errors = rows[predictions].sub(rows.outcome, axis=0).pow(2)
    events = errors.groupby([rows.event, rows.kind]).mean()
    count = len(events)
    if count < 2:
        raise ValueError('At least two event clusters are required')
    if count <= 6:
        indices = np.array(list(itertools.product(range(count), repeat=count)))
        method = f'exact {count}^{count} event resamples with replacement'
    else:
        indices = np.random.default_rng(20261229).integers(0, count, size=(10000, count))
        method = '10000 fixed-seed event resamples with replacement'
    comparisons = {}
    for name in predictions:
        if name == baseline:
            continue
        delta = (events[name] - events[baseline]).to_numpy()
        draws = delta[indices].mean(axis=1)
        comparisons[name] = {'brier_minus_baseline': float(delta.mean()),
            'event_resampling_95': np.quantile(draws, [.025, .975]).tolist(),
            'leave_one_event_out_delta': {
                event: float(np.delete(delta, i).mean()) for i, (event, _) in enumerate(events.index)}}
    return {'rows': len(rows), 'events': count, 'baseline': baseline,
        'event_weighted_brier': events.mean().to_dict(),
        'by_kind_event_weighted_brier': events.groupby(level='kind').mean().to_dict(orient='index'),
        'event_scores': events.reset_index().to_dict(orient='records'),
        'paired_comparisons': comparisons, 'resampling': method,
        'interpretation': 'Positive Brier difference favors the baseline. Small, previously reviewed event clusters make these intervals exploratory. No causal claim or model promotion.'}

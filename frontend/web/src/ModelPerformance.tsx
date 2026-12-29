import { useState } from 'react'
import { Activity, ChartNoAxesCombined, Crosshair, Target } from 'lucide-react'
import { Badge, CardHead, Metric, TableScroll, card, control, figure } from './dashboard-ui'
import { percent } from './risk-service'
import { evaluate, evaluationScores as scores, evaluationVersions as versions, evaluationWindow } from './demo-evaluation'
const metrics = [
  ['Precision', 'Share of predicted positives that were correct.', Target],
  ['Recall', 'Share of actual positives identified.', Crosshair],
  ['F1 score', 'Balance between precision and recall.', Activity],
  ['PR-AUC', 'Step-wise area across score thresholds.', ChartNoAxesCombined],
] as const

export default function ModelPerformance() {
  const [selected, setSelected] = useState(0)
  const [cutoff, setCutoff] = useState(.5)
  const version = versions[selected], other = versions[1 - selected]
  const result = evaluate(version, cutoff), baseline = evaluate(other, cutoff)
  const prevalence = result.positives / (result.positives + result.negatives)
  const bins = scores.map((score, i) => {
    const count = version.positive[i] + version.negative[i]
    return { score, count, observed: version.positive[i] / count }
  })
  return <div className="grid gap-5">
    <section className={card}><CardHead title="Evaluation setup" subtitle="Example classification: underperforming an equally weighted fictional benchmark over 90 days."><Badge tone="amber">Illustrative · Not backtested</Badge></CardHead>
      <div className="grid gap-3 border-t border-line p-4 sm:grid-cols-2 sm:p-5 xl:grid-cols-4">
        <label className="grid gap-1 text-sm font-medium">Model version<select className={control} value={selected} onChange={e => setSelected(+e.target.value)}>{versions.map(({ name, label }, i) => <option value={i} key={name}>{name} · {label}</option>)}</select></label>
        <label className="grid gap-1 text-sm font-medium">Alert threshold<select className={control} value={cutoff} onChange={e => setCutoff(+e.target.value)}>{scores.map(n => <option key={n} value={n}>{percent(n)}</option>)}</select></label>
        {[['Training period', version.train], ['Held-out test period', evaluationWindow]].map(([label, period]) => <div key={label} className="rounded-lg bg-depth px-3 py-2 text-sm"><p className="text-muted">{label}</p><p className="mt-1 font-semibold">{period}</p></div>)}
      </div>
    </section>
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{metrics.map(([label, detail, icon], i) => <Metric key={label} label={label} value={percent(result.values[i])} detail={detail} icon={icon} />)}</div>
    <div className="grid items-start gap-5 md:max-lg:grid-cols-2 xl:grid-cols-2">
      <section className={card}><CardHead title="Confusion matrix" subtitle={`${result.positives + result.negatives} examples · Positive at a score of ${percent(cutoff)} or higher`} />
        <div className="px-4 pb-5 sm:px-5"><table className="w-full table-fixed border-separate border-spacing-1 text-center text-sm"><thead><tr><th scope="col" className="text-left">Actual outcome</th><th scope="col">Predicted positive</th><th scope="col">Predicted negative</th></tr></thead><tbody>
          {([['Positive', ['True positive', result.tp], ['False negative', result.fn]], ['Negative', ['False positive', result.fp], ['True negative', result.tn]]] as const).map(([label, a, b]) => <tr key={label}><th scope="row" className="text-left font-medium">{label}</th>{[a, b].map(([name, count]) => <td key={name} className={`rounded-md px-1 py-3 ${name.startsWith('True') ? 'bg-gain-bg text-gain' : 'bg-warn-bg text-warn'}`}><strong className={`${figure} block text-xl font-medium`}>{count}</strong>{name}</td>)}</tr>)}
        </tbody></table></div>
      </section>
      <section className={card}><CardHead title="Calibration" subtitle="Observed positive rate versus predicted probability." />
        <figure className="px-5 pb-5">
          <div aria-hidden="true" className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-2">
            <div className="flex h-38 flex-col justify-between text-right text-xs text-muted"><span>100%</span><span>50%</span><span>0%</span></div>
            <svg className="h-38 w-full overflow-visible" viewBox="0 0 400 150" preserveAspectRatio="none">
              <path d="M0 0H400M0 75H400M0 150H400" stroke="var(--chart-grid)" vectorEffect="non-scaling-stroke" />
              <line x1="0" y1="150" x2="400" y2="0" stroke="var(--muted)" strokeDasharray="5 4" vectorEffect="non-scaling-stroke" />
              <polyline points={bins.map(b => `${b.score * 400},${(1 - b.observed) * 150}`).join(' ')} fill="none" stroke="var(--primary)" strokeWidth="3" vectorEffect="non-scaling-stroke" />
              {bins.map(b => <path key={b.score} d={`M${b.score * 400} ${(1 - b.observed) * 150}h.01`} stroke="var(--primary)" strokeWidth="7" strokeLinecap="round" vectorEffect="non-scaling-stroke" />)}
            </svg>
            <div className="col-start-2 flex justify-between text-xs text-muted"><span>0%</span><span>50%</span><span>100%</span></div>
          </div>
          <figcaption className="mt-3 text-sm text-muted">Horizontal: predicted probability. Vertical: observed rate. Dashed: ideal calibration.</figcaption>
          <details className="mt-2"><summary className="flex min-h-11 items-center text-sm font-semibold text-primary">View calibration data</summary><table className="w-full table-fixed text-left text-sm"><thead><tr><th scope="col">Predicted</th><th scope="col">Observed</th><th scope="col">Cases</th></tr></thead><tbody>{bins.map(b => <tr key={b.score} className="border-t border-line"><td className="py-2">{percent(b.score)}</td><td>{percent(b.observed)}</td><td>{b.count}</td></tr>)}</tbody></table></details>
        </figure>
      </section>
    </div>
    <section className={card}><CardHead title="Precision–recall trade-off" subtitle="Step curve for the illustrative score bins. Dashed line: a constant classifier at the positive prevalence." />
      <figure className="px-5 pb-5"><div className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-2"><div className="flex h-44 flex-col justify-between text-xs text-muted"><span>100%</span><span>50%</span><span>0%</span></div><svg aria-hidden="true" className="h-44 w-full" viewBox="0 0 400 150" preserveAspectRatio="none"><path d="M0 0H400M0 75H400M0 150H400" stroke="var(--line)" vectorEffect="non-scaling-stroke" /><line x2="400" y1={(1-prevalence)*150} y2={(1-prevalence)*150} stroke="var(--muted)" strokeDasharray="5 4" vectorEffect="non-scaling-stroke" /><path d={result.pr.map((p,i) => i === 0 ? 'M0 0' : `V${(1-p.precision)*150} H${p.recall*400}`).join(' ')} fill="none" stroke="var(--primary)" strokeWidth="2.5" vectorEffect="non-scaling-stroke" /></svg><div className="col-start-2 flex justify-between text-xs text-muted"><span>0%</span><span>Recall</span><span>100%</span></div></div>
      <figcaption className="mt-2 text-sm text-muted">Brier score (lower is better): {result.brier.toFixed(3)} · ROC-AUC: {result.rocAuc.toFixed(3)} · Constant baseline PR-AUC: {percent(prevalence)}.</figcaption>
      <details><summary className="flex min-h-11 items-center text-sm font-semibold text-primary">View curve data</summary><table className="w-full text-left text-sm"><thead><tr>{['Cutoff','Recall','Precision'].map(h => <th key={h} scope="col">{h}</th>)}</tr></thead><tbody>{result.pr.slice(1).map(p => <tr key={p.cutoff} className="border-t border-line"><td className="py-2">{percent(p.cutoff)}</td><td>{percent(p.recall)}</td><td>{percent(p.precision)}</td></tr>)}</tbody></table></details></figure>
    </section>
    <section className={card}><CardHead title="Version comparison" subtitle="Both examples share the same test window and class balance. Change the selected version to reverse the comparison." />
      <div className="px-5 pb-5"><TableScroll label="Model version comparison"><table className="w-full table-fixed text-left text-sm"><thead><tr className="text-muted"><th scope="col" className="w-[33%] pb-2">Metric</th><th scope="col" className="pb-2 text-right">{version.name}</th><th scope="col" className="pb-2 text-right">{other.name}</th><th scope="col" className="pb-2 text-right">Δ (pp)</th></tr></thead><tbody>
        {metrics.map(([label], i) => { const delta = (result.values[i] - baseline.values[i]) * 100; return <tr key={label} className="border-t border-line"><th scope="row" className="py-3 font-medium">{label}</th><td className="text-right">{percent(result.values[i])}</td><td className="text-right">{percent(baseline.values[i])}</td><td className={`text-right font-semibold ${delta >= 0 ? 'text-gain' : 'text-risk'}`}>{delta >= 0 ? '+' : ''}{delta.toFixed(1)}</td></tr> })}
      </tbody></table></TableScroll></div>
    </section>
    <section className={card}><CardHead title="Limitations" subtitle="What these numbers do not establish." /><ul className="list-disc space-y-2 px-9 pb-5 text-sm text-muted">
      <li>The periods and versions are examples. No training or historical test was performed, and these metrics do not evaluate the live demo predictor.</li>
      <li>Precision, recall, and F1 change with the threshold. PR-AUC here uses step-wise integration (average precision); the positive rate in this example is {percent(result.positives / (result.positives + result.negatives))}.</li>
      <li>Calibration uses five fictional score groups. It does not show that probabilities are reliable on actual companies or during market shocks.</li>
    </ul></section>
  </div>
}

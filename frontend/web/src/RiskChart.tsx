import { useEffect, useRef, useState } from 'react'
import { RippleLoading } from './dashboard-ui'

type Props = { values: number[]; labels?: string[]; kind: 'line' | 'bar' | 'histogram'; dark: boolean; description: string }
type Plot = { react: (el: HTMLDivElement, data: unknown[], layout: object, config: object) => Promise<unknown>; purge: (el: HTMLDivElement) => void }

export default function RiskChart({ values, labels, kind, dark, description }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const [error, setError] = useState(false)
  const [ready, setReady] = useState(false)
  const [observation, setObservation] = useState<number>()
  const max = Math.max(...values, 1), step = max / 20
  const counts = Array.from({ length: 20 }, () => 0)
  if (kind === 'histogram') values.forEach(value => { counts[Math.max(0, Math.min(19, Math.floor(value / step)))]++ })
  const count = kind === 'histogram' ? counts.length : values.length
  const point = Math.min(observation ?? count - 1, count - 1)
  const rupee = (n: number) => `₹${n.toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
  const reading = point < 0 ? 'No observations' : kind === 'histogram'
    ? `${rupee(point * step)} to ${rupee((point + 1) * step)} · ${counts[point]} runs`
    : `${labels?.[point] ?? `Point ${point + 1}`} · ${rupee(values[point])}`
  useEffect(() => {
    const div = host.current
    if (!div) return
    let live = true, chart: Plot | undefined
    let observer: ResizeObserver | undefined
    import('plotly.js-basic-dist-min').then(({ default: plot }) => {
      if (!live) return
      chart = plot as Plot
      const tokens = getComputedStyle(div)
      const color = tokens.getPropertyValue('--chart-main').trim()
      const compact = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 })
      const rupees = (numbers: number[]) => ({ tickvals: numbers, ticktext: numbers.map(n => n >= 1e7 ? `₹${compact.format(n / 1e7)} Cr` : n >= 1e5 ? `₹${compact.format(n / 1e5)} L` : `₹${compact.format(n)}`) })
      const lo = kind === 'line' ? Math.min(...values) * .97 : 0, hi = Math.max(...values, 1)
      const ticks = Array.from({ length: 5 }, (_, i) => lo + (hi - lo) * i / 4)
      const binWidth = hi / 20
      const bins = Array.from({ length: 20 }, () => 0)
      if (kind === 'histogram') values.forEach(n => { bins[Math.min(19, Math.floor(n / binWidth))]++ })
      const hovertext = (numbers: number[]) => numbers.map(rupee)
      const data = kind === 'line' ? { type: 'scatter', mode: 'lines', x: labels, y: values, text: hovertext(values), hovertemplate: '%{x} · %{text}<extra></extra>', line: { color, width: 2.5 }, fill: 'tozeroy', fillcolor: tokens.getPropertyValue('--chart-fill').trim() } :
        kind === 'histogram' ? { type: 'bar', x: bins.map((_, i) => binWidth * (i + .5)), y: bins, text: bins.map((_, i) => `${hovertext([i * binWidth])[0]}–${hovertext([(i + 1) * binWidth])[0]}`), hovertemplate: '%{text} · %{y} simulations<extra></extra>', marker: { color } } :
        { type: 'bar', x: labels, y: values, text: hovertext(values), hovertemplate: '%{x} · %{text}<extra></extra>', marker: { color } }
      const draw = () => chart?.react(div, [data], {
        margin: { l: kind === 'histogram' ? 42 : 62, r: 18, t: 14, b: kind === 'histogram' ? 52 : 32 }, autosize: true, showlegend: false, bargap: .22,
        paper_bgcolor: 'transparent', plot_bgcolor: 'transparent', font: { family: 'IBM Plex Sans, sans-serif', color: tokens.getPropertyValue('--chart-ink').trim(), size: 12 }, separators: '.,',
        hovermode: kind === 'line' ? 'closest' : 'x', dragmode: false,
        xaxis: { showgrid: false, showspikes: true, spikemode: 'across', spikethickness: 1, spikecolor: color, nticks: div.clientWidth < 420 ? 3 : 5, automargin: true, ...(kind === 'histogram' ? { ...rupees(div.clientWidth < 420 ? ticks.filter((_, i) => i % 2 === 0) : ticks), title: { text: 'Estimated loss (₹)' } } : {}) },
        yaxis: { gridcolor: tokens.getPropertyValue('--chart-grid').trim(), showspikes: kind === 'line', spikemode: 'across', spikethickness: 1, spikecolor: color, zeroline: false, automargin: true, ...(kind === 'histogram' ? { title: { text: 'Runs' } } : { ...rupees(ticks), range: [lo, hi * 1.06] }) },
      }, { displayModeBar: false, responsive: false, scrollZoom: false, doubleClick: false })
      let width = div.clientWidth
      observer = new ResizeObserver(() => {
        if (live && width !== div.clientWidth) { width = div.clientWidth; draw()?.catch(() => { if (live) setError(true) }) }
      })
      observer.observe(div)
      return draw()?.then(() => { if (live) setReady(true) })
    }).catch(() => { if (live) setError(true) })
    return () => { live = false; observer?.disconnect(); chart?.purge(div) }
  }, [values, labels, kind, dark])
  return <div className="min-w-0">
    {error ? <p role="alert" className="p-4 text-sm text-muted">The chart could not load. Use the observation slider to read its values.</p> : <div className="relative min-w-0"><div ref={host} role="img" aria-label={description} className="h-[245px] w-full min-w-0" />{!ready && <div className="absolute inset-0 overflow-hidden"><RippleLoading>Loading chart…</RippleLoading></div>}</div>}
    {count > 0 && <label className="grid min-h-11 gap-1 px-4 pb-3 text-sm sm:grid-cols-[auto_minmax(4rem,1fr)_auto] sm:items-center"><span className="text-muted">{kind === 'histogram' ? 'Loss range' : 'Observation'}</span><input aria-valuetext={reading} type="range" min={0} max={count - 1} value={point} onChange={e => setObservation(+e.target.value)} className="min-h-11 min-w-0 accent-primary" /><output className="text-muted">{reading}</output></label>}
  </div>
}

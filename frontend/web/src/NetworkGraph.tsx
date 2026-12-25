import { useEffect, useRef, useState } from 'react'
import cytoscape from 'cytoscape'
import type { Core, ElementDefinition, EventObject, StylesheetStyle } from 'cytoscape'
import { Crosshair, Expand, Minus, Plus } from 'lucide-react'
import { company, percent, type Company, type Impact, type Link } from './risk-service'
import type { CorrelationEdge } from './dependency-model'

type Props = { nodes: Company[]; links: Link[]; correlations?: CorrelationEdge[]; owned: string[]; impacts: Impact[]; selected?: string; locate?: { id: string }; highlighted?: string[]; dark: boolean; spread?: boolean; playing?: boolean; expanded?: boolean; labels?: boolean; signature?: boolean; speedMs?: number; emptyMessage?: string; onSelect: (id: string, kind: 'node' | 'edge') => void }
const noCorrelations: CorrelationEdge[] = []
const compactPositions: Record<string, [number, number]> = {
  SURY: [120, 35], MEGH: [35, 130], NEEL: [270, 68], VYRA: [145, 146], NILA: [270, 187],
  TARA: [58, 249], KAVR: [172, 242], VARU: [107, 339], ARUN: [265, 316],
}

const mark = (path: string, color: string) => `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`)}`
const factory = '<path d="M3 20V9l6 4V8l6 4V4h4l2 16H3Z M7 17h1m3 0h1m3 0h1"/>'
const bank = '<path d="m3 9 9-5 9 5H3Zm2 10h14M7 10v6m5-6v6m5-6v6"/>'
const paths: Record<string, string> = {
  Metals: factory, Manufacturing: factory, Banking: bank, Finance: bank,
  Automotive: '<path d="m5 12 2-5h10l2 5M4 17h16v-5H4v5Zm2 0v2m12-2v2m-11-5h1m8 0h1"/>',
  Energy: '<path d="m13 2-8 12h6l-1 8 9-12h-6l1-8Z"/>',
  Infrastructure: '<path d="M3 19h18M5 19V9h6v10m0 0V5h7v14m-4-10h1m-1 4h1m-7 0h1"/>',
  Logistics: '<path d="M3 6h11v11H3zm11 5h4l3 3v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
  Technology: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 3v3m6-3v3m-6 12v3m6-3v3M3 9h3m-3 6h3m12-6h3m-3 6h3"/>',
}

export default function NetworkGraph({ nodes, links, correlations = noCorrelations, owned, impacts, selected, locate, highlighted = [], dark, spread, playing, expanded, labels = true, signature = false, speedMs = 1100, emptyMessage = 'No companies match these filters.', onSelect }: Props) {
  const host = useRef<HTMLDivElement>(null), graph = useRef<Core | null>(null)
  const contours = useRef<SVGGElement>(null)
  const particles = useRef<SVGGElement>(null)
  const [zoomLevel, setZoomLevel] = useState(100)
  const [hoverNode, setHoverNode] = useState('')
  const callback = useRef(onSelect)
  callback.current = onSelect
  const topology = [...nodes.map(n => n.id), '|', ...links.map(l => l.id), '|', ...correlations.map(l => l.id)].join(',')
  useEffect(() => {
    if (!host.current) return
    const elements: ElementDefinition[] = [
      ...nodes.map(n => ({ data: { id: n.id, label: n.name }, position: { x: n.x, y: n.y } })),
      ...links.map(l => ({ data: { id: l.id, source: l.from, target: l.to, type: l.type, evidence: l.verified ? 'verified' : 'hypothetical', strength: percent(l.weight), width: 1.15 + l.weight * (signature ? 6 : 2) } })),
      ...correlations.map(l => ({ data: { id: l.id, source: l.from, target: l.to, evidence: 'correlation', strength: `r ${l.coefficient.toFixed(2)}`, width: 2 } })),
    ]
    const cy = cytoscape({ container: host.current, elements, layout: { name: 'preset', fit: false }, minZoom: .25, maxZoom: 2.5, boxSelectionEnabled: false, autoungrabify: true, autounselectify: true, userZoomingEnabled: false })
    graph.current = cy
    cy.on('tap', 'node, edge', (e: EventObject) => callback.current(e.target.id(), e.target.isNode() ? 'node' : 'edge'))
    cy.on('mouseover', 'node', (e: EventObject) => setHoverNode(e.target.id()))
    cy.on('mouseout', 'node', () => setHoverNode(''))
    if (signature) cy.on('zoom', () => setZoomLevel(Math.round(cy.zoom() * 100)))
    let compact: boolean | undefined
    const resize = new ResizeObserver(() => {
      cy.resize()
      const small = signature && cy.width() < 560
      if (compact !== small) {
        compact = small
        cy.batch(() => nodes.forEach(n => {
          const [x, y] = (small && compactPositions[n.id]) || [n.x, n.y]
          const element = cy.getElementById(n.id)
          element.position({ x, y })
          element.data('label', small ? n.id : n.name)
        }))
      }
      if (nodes.length) cy.fit(undefined, signature ? small ? 12 : 28 : 40)
    })
    resize.observe(host.current)
    return () => { resize.disconnect(); cy.destroy(); graph.current = null }
  }, [topology, signature])
  useEffect(() => {
    const cy = graph.current
    if (!cy) return
    const tokens = getComputedStyle(host.current!)
    const token = (name: string) => tokens.getPropertyValue(name).trim()
    const ink = signature ? '#EAF3F5' : token('--ink')
    const color = signature ? '#A9E6F4' : token('--primary')
    const pale = signature ? '#153747' : token('--selected')
    const edge = signature ? '#7EBED2' : token('--control-line')
    const labelBg = signature ? '#0B2433' : token('--depth')
    const style: StylesheetStyle[] = [
      { selector: 'node', style: { label: labels ? 'data(label)' : '', 'font-family': 'IBM Plex Sans, sans-serif', 'font-size': signature ? 19 : 16, 'font-weight': 600, color: ink, 'text-valign': 'bottom', 'text-margin-y': 8, 'text-wrap': 'wrap', 'text-max-width': '126px', 'text-background-color': labelBg, 'text-background-opacity': 1, 'text-background-padding': '3px', width: signature ? 58 : 46, height: signature ? 58 : 46, 'background-color': pale, 'border-color': edge, 'border-width': 1.4, 'background-image': 'data(icon)', 'background-width': 23, 'background-height': 23, 'background-image-crossorigin': 'anonymous' } },
      { selector: 'node.owned', style: { 'border-width': 3, 'border-color': color, 'border-style': 'double' } },
      { selector: 'node.stressed', style: { 'background-color': dark || signature ? '#533c22' : '#fae9c6', 'border-color': dark || signature ? '#ffc66a' : '#a76410', 'underlay-color': '#e8a317', 'underlay-opacity': .17, 'underlay-padding': 8 } },
      { selector: 'node.origin', style: { width: signature ? 64 : 54, height: signature ? 64 : 54, 'background-color': dark || signature ? '#613536' : '#fae2df', 'border-color': signature ? '#ffada1' : '#c2362b', 'border-width': 3, 'underlay-color': '#c2362b', 'underlay-padding': 12, 'underlay-opacity': .17 } },
      { selector: 'node.active', style: { 'overlay-color': color, 'overlay-padding': 8, 'overlay-opacity': .21 } },
      { selector: 'edge', style: { width: 'data(width)', 'curve-style': 'bezier', 'line-color': edge, 'target-arrow-color': edge, 'target-arrow-shape': 'triangle', 'arrow-scale': .83 } },
      { selector: 'edge[type = "Credit"]', style: { 'line-style': 'dashed' } },
      { selector: 'edge[type = "Customer"]', style: { 'line-style': 'dotted' } },
      { selector: 'edge.travelled', style: { 'line-color': '#ac680b', 'target-arrow-color': '#ac680b', width: 3 } },
      { selector: 'edge.active', style: { 'line-color': color, 'target-arrow-color': color, width: 4 } },
      { selector: 'node.muted', style: { 'background-opacity': .42, 'border-opacity': .4, 'background-image-opacity': .64 } },
      { selector: 'edge.muted', style: { opacity: .28 } },
    ]
    if (signature) style.push(
      { selector: 'node.active', style: { 'border-color': color, 'border-width': 3 } },
      { selector: 'edge', style: { 'line-style': 'solid', 'arrow-scale': 1.2, 'line-opacity': .8 } },
      { selector: 'edge[evidence = "hypothetical"]', style: { 'line-style': 'dashed', 'line-color': '#eac38a', 'target-arrow-color': '#eac38a' } },
      { selector: 'edge[evidence = "correlation"]', style: { 'line-style': 'dotted', 'line-color': '#cbb7ff', 'target-arrow-shape': 'none' } },
      { selector: 'edge.context', style: { 'line-opacity': 1, label: 'data(strength)', 'font-family': 'IBM Plex Sans, sans-serif', 'font-size': 16, 'font-weight': 600, color: ink, 'text-background-color': labelBg, 'text-background-opacity': 1, 'text-background-padding': '3px' } },
      { selector: 'edge.travelled', style: { 'line-color': '#ffcb80', 'target-arrow-color': '#ffcb80', 'line-opacity': 1, opacity: 1, width: 4 } },
      { selector: 'edge.active', style: { 'line-color': color, 'target-arrow-color': color, 'line-opacity': 1, opacity: 1, width: 5 } },
    )
    const focus = cy.getElementById(hoverNode || selected || '')
    const contextual = focus.nodes().length ? focus.nodes().closedNeighborhood() : focus.edges().length ? focus.union(focus.edges().connectedNodes()) : null
    cy.batch(() => {
      cy.nodes().forEach(n => {
        const impact = impacts.find(i => i.id === n.id())
        n.data('icon', mark(paths[company(n.id()).sector] ?? factory, impact?.step === 0 ? (dark || signature ? '#ffc5bd' : '#9e3028') : color))
        n.classes([owned.includes(n.id()) ? 'owned' : '', impact ? impact.step === 0 ? 'origin' : 'stressed' : '', focus.id() === n.id() || highlighted.includes(n.id()) ? 'active' : '', contextual && !contextual.contains(n) && !impact ? 'muted' : ''].filter(Boolean))
      })
      cy.edges().forEach(e => {
        const travelled = spread && impacts.some(i => i.link?.id === e.id())
        e.classes([focus.id() === e.id() ? 'active' : '', contextual ? contextual.contains(e) ? 'context' : travelled ? '' : 'muted' : '', travelled ? 'travelled' : ''].filter(Boolean))
      })
    })
    cy.style(style)
    const latestStep = Math.max(0, ...impacts.map(i => i.step))
    const updateContours = () => {
      const group = contours.current
      if (!group) return
      let index = 0
      for (const i of impacts) {
        const node = cy.getElementById(i.id)
        if (!node.length) continue
        const point = node.renderedPosition()
        for (const radius of i.step === 0 ? [34, 43, 53] : [30, 38]) {
          let ring = group.children[index]
          if (!ring) { ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle'); group.appendChild(ring) }
          ring.setAttribute('cx', String(point.x)); ring.setAttribute('cy', String(point.y))
          ring.setAttribute('r', String(radius * cy.zoom()))
          ring.setAttribute('stroke', signature ? (i.step === 0 ? '#ffada1' : '#ffcb80') : i.step === 0 ? 'var(--risk)' : 'var(--warn)')
          ring.setAttribute('class', playing && i.step === latestStep ? 'motion-safe:animate-pulse' : '')
          index++
        }
      }
      while (group.children.length > index) group.lastElementChild?.remove()
    }
    updateContours()
    cy.on('viewport resize', updateContours)
    return () => { cy.off('viewport resize', updateContours) }
  }, [topology, owned, impacts, selected, highlighted, hoverNode, dark, spread, playing, labels, signature])
  useEffect(() => {
    const cy = graph.current, layer = particles.current
    if (!cy || !layer || !playing || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const latest = Math.max(0, ...impacts.map(i => i.step))
    const entries = impacts.filter(i => i.step === latest && i.link)
    const ns = 'http://www.w3.org/2000/svg'
    const active = entries.flatMap(i => {
      const edge = cy.getElementById(i.link!.id)
      if (!edge.length) return []
      const glow = document.createElementNS(ns, 'circle')
      glow.setAttribute('r', '5'); glow.setAttribute('fill', '#fff0c4'); glow.setAttribute('stroke', '#ffbd65')
      const motion = document.createElementNS(ns, 'animateMotion')
      motion.setAttribute('dur', `${speedMs * .85}ms`); motion.setAttribute('fill', 'freeze')
      motion.setAttribute('begin', 'indefinite')
      glow.appendChild(motion); layer.appendChild(glow)
      return [{ edge, motion }]
    })
    const update = () => active.forEach(({ edge, motion }) => {
      const a = edge.renderedSourceEndpoint(), b = edge.renderedTargetEndpoint(), p = edge.renderedControlPoints()?.[0]
      if (a && b) motion.setAttribute('path', p ? `M${a.x} ${a.y}Q${p.x} ${p.y} ${b.x} ${b.y}` : `M${a.x} ${a.y}L${b.x} ${b.y}`)
    })
    update()
    active.forEach(({ motion }) => motion.beginElement?.())
    cy.on('viewport resize', update)
    return () => { cy.off('viewport resize', update); layer.replaceChildren() }
  }, [topology, impacts, playing, signature, speedMs])
  useEffect(() => {
    const cy = graph.current
    if (!cy || !locate) return
    const element = cy.getElementById(locate.id)
    if (element.length) cy.center(element)
  }, [locate])
  function zoom(factor: number) {
    const cy = graph.current
    if (cy) cy.zoom({ level: Math.min(2.5, Math.max(.25, cy.zoom() * factor)), renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } })
  }
  return <div className={`relative isolate overflow-hidden ${signature ? `bg-[radial-gradient(ellipse_at_46%_44%,#1C4B5F,#0B2433_77%)] text-foam ${expanded ? 'h-[max(440px,calc(100dvh-15rem))]' : 'h-[440px] sm:h-[490px] 2xl:h-[535px]'}` : `border-y border-line bg-depth ${expanded ? 'h-[max(350px,calc(100dvh-20rem))]' : 'h-[330px] sm:h-[400px]'}`}`}>
    <div aria-hidden="true" className={`absolute inset-0 bg-size-[24px_24px] ${signature ? 'bg-[linear-gradient(#85b9d01b_1px,transparent_1px),linear-gradient(90deg,#85b9d01b_1px,transparent_1px)]' : 'bg-[radial-gradient(circle,var(--dot)_1px,transparent_1px)]'}`} />
    <svg aria-hidden="true" className="absolute inset-0 size-full text-primary" viewBox="0 0 800 390" preserveAspectRatio="xMidYMid slice">
      {[0, 1, 2, 3, 4, 5, 6].map(i => <path key={i} d="M-92 332C-41 197 118 22 264 19c125-2 164 109 291 55s212-13 278 76" transform={`translate(0 ${i * 22 - 42})`} fill="none" stroke="currentColor" strokeOpacity=".09" />)}
    </svg>
    <svg aria-hidden="true" className={`pointer-events-none absolute inset-x-0 w-full ${signature ? 'top-10 h-[calc(100%-5rem)]' : 'inset-y-0 h-full'}`}><g ref={contours} fill="none" strokeOpacity=".4" /></svg>
    <div ref={host} aria-hidden="true" className={`absolute inset-x-0 ${signature ? 'inset-y-10' : 'inset-y-0'}`} />
    <svg aria-hidden="true" className={`pointer-events-none absolute inset-x-0 w-full ${signature ? 'top-10 h-[calc(100%-5rem)]' : 'inset-y-0 h-full'}`}><g ref={particles} /></svg>
    {signature && <><p className="pointer-events-none absolute top-3 left-4 text-sm font-semibold tracking-wide text-mist">DEPENDENCY MAP <span className="hidden sm:inline">/ DEMO</span></p><p className="pointer-events-none absolute top-3 right-4 text-sm text-mist">{zoomLevel}%</p></>}
    {!nodes.length && <p className={`pointer-events-none absolute inset-0 grid place-items-center px-6 text-center text-sm ${signature ? 'text-mist' : 'text-muted'}`}>{emptyMessage}</p>}
    <div className={`absolute right-3 bottom-3 flex gap-0.5 rounded-lg border p-0.5 ${signature ? 'border-[#6A8D9E] bg-ocean' : 'border-line bg-surface'}`}>
      {[[Minus, 'Zoom out', () => zoom(.8)], [Plus, 'Zoom in', () => zoom(1.25)], [Expand, 'Fit network', () => graph.current?.fit(undefined, signature ? 28 : 40)], ...(signature ? [[Crosshair, 'Center selection', () => { const cy = graph.current; const element = cy?.getElementById(selected ?? ''); if (element?.length) cy?.center(element) }]] : [])].map(([Icon, label, action]) => {
        const Glyph = Icon as typeof Plus
        return <button type="button" key={label as string} aria-label={label as string} title={label as string} disabled={!nodes.length || (label === 'Center selection' && !selected)} onClick={action as () => void} className={`grid size-11 place-items-center rounded-md ${signature ? 'hover:bg-ocean-raised' : 'hover:bg-depth'}`}><Glyph size={17} /></button>
      })}
    </div>
  </div>
}

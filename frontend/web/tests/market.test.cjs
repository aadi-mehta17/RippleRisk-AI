const { existsSync, readFileSync } = require('node:fs')
const path = require('node:path')
const { createRequire } = require('node:module')
const { test } = require('node:test')
const assert = require('node:assert/strict')
const ts = require('typescript')
const { renderToStaticMarkup } = require('react-dom/server')
const { createElement } = require('react')

// Compile just the domain and UI modules used here; type safety is checked separately by tsc.
const cache = new Map()
function load(relative) {
  const stem = path.resolve(__dirname, '..', 'src', relative)
  const file = /\.(ts|tsx)$/.test(stem) ? stem : [`${stem}.ts`, `${stem}.tsx`].find(existsSync)
  assert.ok(file, `Missing test module ${relative}`)
  if (cache.has(file)) return cache.get(file).exports
  const source = readFileSync(file, 'utf8').replaceAll('import.meta.env.', '({}).')
  const build = ts.transpileModule(source, { fileName: file, compilerOptions: {
    module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX,
  } }).outputText
  const module = { exports: {} }
  cache.set(file, module)
  const nearestRequire = createRequire(file)
  const requireModule = spec => spec.startsWith('.') ? load(path.resolve(path.dirname(file), spec)) : nearestRequire(spec)
  new Function('require', 'module', 'exports', build)(requireModule, module, module.exports)
  return module.exports
}
const { applyScreen, demoStatements, demoStocks, indices, newsArticles, searchStocks, sharedCloses, thresholdMet, validCatalog, validHistory, validStatements, watchKey } = load('market-service')
const { simulatePaths, defaultPathConfig, readPortfolioCsv } = load('portfolio-models')
const { scenarioResults, defaultScenario, mockPortfolio, impactPath, riskService } = load('risk-service')
const { defaultDependencyFilters, dependencyView } = load('dependency-model')
const { Badge, Metric } = load('dashboard-ui.tsx')
const { Activity } = require('lucide-react')
const stocks = demoStocks(new Date('2026-04-22T11:00:00Z'))
const { resolveDataConfig } = load('data-config')
const { createMarketApi } = load('market-api')

test('demo mode is the default and never sends requests, even with a configured base URL', async () => {
  assert.deepEqual(resolveDataConfig(), { mode: 'demo' })
  const config = resolveDataConfig('demo', 'https://api.example.test')
  let calls = 0
  const api = createMarketApi(config, async () => { calls++; return Response.json([]) })
  await assert.rejects(api.catalog(), /disabled in demo mode/)
  assert.equal(calls, 0)
})

test('API mode uses encoded paths and abort signals; invalid responses never return fixtures', async () => {
  assert.equal(resolveDataConfig(undefined, 'https://api.example.test').mode, 'api')
  assert.equal(resolveDataConfig('api', 'https://user:pass@api.example.test').baseUrl, null)
  const missing = createMarketApi(resolveDataConfig('api'))
  await assert.rejects(missing.catalog(), /VITE_API_BASE_URL/)
  const config = resolveDataConfig('api', 'http://localhost:8000/gateway///')
  const signal = new AbortController().signal
  const api = createMarketApi(config, async (url, options) => {
    assert.equal(options.signal, signal)
    assert.equal(options.credentials, 'omit')
    assert.equal(options.headers.get('Accept'), 'application/json')
    if (url.endsWith('/api/stocks')) return Response.json([stocks.find(stock => stock.pilotId)])
    if (url.endsWith('/api/stocks/M%26M/history')) return Response.json(stocks[0].history)
    if (url.endsWith('/api/stocks/M%26M/financials?period=quarterly')) return Response.json([])
    assert.fail(`Unexpected URL: ${url}`)
  })
  assert.equal((await api.catalog(signal))[0].pilotId, undefined)
  assert.equal((await api.history('M&M', signal)).length, 90)
  assert.deepEqual(await api.financials('M&M', 'Quarterly', signal), [])
  await assert.rejects(createMarketApi(config, async () => Response.json({ stocks })).catalog(), /schema/)
  await assert.rejects(createMarketApi(config, async () => new Response('offline', { status: 503 })).catalog(), /HTTP 503/)
  await assert.rejects(createMarketApi(config, async () => new Response('<html>')).catalog(), /valid JSON/)
})

test('evidence layers separate synthetic correlations from shock-carrying dependencies', () => {
  const all = dependencyView(defaultDependencyFilters, [])
  const correlations = dependencyView({ ...defaultDependencyFilters, kinds: ['correlation'] }, []).edges
  assert.ok(correlations.length > 0)
  assert.ok(correlations.every(e => Math.abs(e.coefficient) <= 1 && !('weight' in e)))
  assert.equal(all.edges.filter(e => e.kind === 'verified').length, riskService.links.filter(e => e.verified).length)
  const propagated = riskService.simulate(defaultScenario).flatMap(i => i.link ? [i.link.id] : [])
  assert.ok(propagated.length > 0)
  assert.ok(correlations.every(edge => !propagated.includes(edge.id)))
})

test('hop filters respect stress direction and holdings without leaving orphan edges', () => {
  const filters = { ...defaultDependencyFilters, depth: '1' }
  for (const [direction, endpoint] of [['Downstream', 'from'], ['Upstream', 'to']]) {
    const view = dependencyView({ ...filters, direction }, [])
    assert.ok(view.edges.length > 0)
    assert.ok(view.edges.every(e => e[endpoint] === filters.focus && e.kind !== 'correlation'))
    assert.ok(view.edges.every(e => view.nodes.some(n => n.id === e.from) && view.nodes.some(n => n.id === e.to)))
  }
  const view = dependencyView({ ...filters, holdingsOnly: true, minimum: 30, kinds: ['verified'] }, ['VYRA'])
  assert.ok(view.edges.length > 0)
  assert.ok(view.edges.every(e => e.kind === 'verified' && e.weight >= .3 && [e.from,e.to].includes('VYRA')))
})

test('shock explanations follow the actual chosen edges back to a direct impact', () => {
  const impacts = riskService.simulate(defaultScenario)
  const target = impacts.reduce((furthest, impact) => impact.step > furthest.step ? impact : furthest)
  const path = impactPath(impacts, target.id)
  assert.equal(path[0].id, defaultScenario.origin)
  assert.equal(path.at(-1).id, target.id)
  assert.equal(path.length, target.step + 1)
  for (let i = 1; i < path.length; i++) {
    assert.equal(path[i].link.from, path[i - 1].id)
    assert.equal(path[i].link.to, path[i].id)
  }
  assert.deepEqual(impactPath(impacts, 'not-reached'), [])
})

test('catalog search finds securities by symbol, BSE code, ISIN and sector', () => {
  for (const key of ['RELIANCE', '500325', 'INE002A01018', 'integrated oil']) assert.equal(searchStocks(stocks, key)[0].symbol, 'RELIANCE')
  assert.ok(searchStocks(stocks, 'Technology NSE').length >= 3)
  assert.deepEqual(searchStocks(stocks, 'not-a-listed-security'), [])
})
test('catalog contract rejects incomplete or duplicate records and retains nulls', () => {
  assert.ok(validCatalog(stocks))
  assert.ok(validCatalog([]))
  assert.equal(validCatalog([...stocks, stocks[0]]), false)
  assert.equal(validCatalog([{ ...stocks[0], price: undefined }]), false)
  assert.ok(stocks.some(s => s.status === 'Suspended' && s.price === null && s.history.length === 0))
  assert.ok(stocks.every(s => s.pilotId || s.risk === null))
})
test('history and financial contracts reject incorrect dates, order and OHLC', () => {
  const [a, b] = stocks[0].history
  assert.ok(validHistory([a,b]))
  assert.equal(validHistory([b,a]), false)
  assert.equal(validHistory([{ ...a, high: 0 }]), false)
  assert.equal(validHistory([{ ...a, date: '2026-02-30' }]), false)
  assert.equal(validStatements([{ date: '2025-03-31', revenueCr: null, operatingProfitCr: -30, netIncomeCr: -25 }]), true)
  assert.equal(validStatements([{ date: '2025-03-31', operatingProfitCr: 30, netIncomeCr: 25 }]), false)
})
test('illustrative financial quarters reconcile with the annual totals', () => {
  const annual = demoStatements(stocks[0], 'Annual').at(-1)
  const quarters = demoStatements(stocks[0], 'Quarterly')
  assert.ok(validStatements(quarters))
  for (const key of ['revenueCr', 'operatingProfitCr', 'netIncomeCr']) {
    assert.ok(Math.abs(quarters.slice(-4).reduce((sum, row) => sum + row[key], 0) - annual[key]) < .000001)
  }
  assert.deepEqual(demoStatements(stocks.find(s => s.price === null), 'Quarterly'), [])
})
test('watchlist uses stable catalog IDs, shared dates and inclusive thresholds', () => {
  const pilot = stocks.find(s => s.pilotId)
  assert.equal(watchKey(pilot), pilot.symbol)
  assert.equal(watchKey(stocks[0]), stocks[0].id)
  const sameDay = sharedCloses(stocks[0].history.slice(0, 3), stocks[1].history.slice(2, 5))
  assert.equal(sameDay.length, 1)
  assert.equal(sameDay[0].date, stocks[0].history[2].date)
  assert.equal(thresholdMet(null, { direction: 'below', target: 100 }), false)
  assert.ok(thresholdMet(100, { direction: 'above', target: 100 }))
  assert.ok(thresholdMet(100, { direction: 'below', target: 100 }))
})
test('comparison includes selections outside the current filtered rows', () => {
  const { StockTable } = load('MarketDirectory')
  const markup = renderToStaticMarkup(createElement(StockTable, {
    stocks: [stocks[0]], actions: { comparisonUniverse: stocks, watch: [] }, compare: stocks.slice(0, 2).map(s => s.id),
  }))
  assert.match(markup, /Compare \(2\)/)
  assert.match(markup, /Remove TCS from comparison/)
})
test('news and security links resolve to their views and require account sign-in', () => {
  const { pageFromHash } = load('Workspace')
  assert.equal(pageFromHash(`#news/${newsArticles[0].id}`), 'Market News')
  assert.equal(pageFromHash(`#stock/${encodeURIComponent(stocks[0].id)}`), 'Stock Details')
  assert.equal(pageFromHash('#stock-explorer'), 'Companies')
  const { default: App } = load('App')
  const savedWindow = globalThis.window
  globalThis.window = { location: { hash: `#news/${newsArticles[0].id}` } }
  try {
    assert.match(renderToStaticMarkup(createElement(App)), /Checking your session/)
    const { default: EntryFlow } = load('EntryFlow')
    const markup = renderToStaticMarkup(createElement(EntryFlow, { route: 'Login' }))
    assert.match(markup, /Sign in to access your saved workspace/)
    assert.doesNotMatch(markup, /demo mode|demo without an account|Fill demo details/)
    assert.match(markup, /Sign up/)
    const signup = renderToStaticMarkup(createElement(EntryFlow, { route: 'Sign Up' }))
    assert.match(signup, /Create your account/)
    assert.doesNotMatch(signup, /demo|fictional|prototype/i)
  }
  finally { if (savedWindow === undefined) delete globalThis.window; else globalThis.window = savedWindow }
})
test('screener AND / OR handles percentages and excludes missing metrics', () => {
  const rules = [{ field: 'capCr', op: 'gte', limit: '1000000' }, { field: 'revenueGrowth', op: 'gte', limit: '12' }]
  const both = applyScreen(stocks, rules, 'AND'), either = applyScreen(stocks, rules, 'OR')
  assert.ok(both.length > 0 && either.length > both.length)
  assert.ok(both.every(s => s.capCr >= 1000000 && s.revenueGrowth >= .12))
  assert.ok(either.every(s => s.capCr !== null || s.revenueGrowth !== null))
})
test('index snapshot changes series and the quote agrees with the last point', () => {
  assert.equal(indices().length, 6)
  assert.notEqual(indices(2)[0].value, indices(0)[0].value)
  assert.ok(indices().every(i => i.value === i.points.at(-1)))
})
test('CSV import validates missing or invalid rows before portfolio changes', async () => {
  const csv = body => new File([body], 'holdings.csv')
  assert.deepEqual((await readPortfolioCsv(csv('ticker,shares,cost\r\nVYRA,25,760'))).map(h => h.shares), [25])
  for (const [contents, error] of [
    ['', /empty/], ['ticker,shares', /at least one/], ['ticker,shares\nBAD,1', /unknown demo ticker/],
    ['ticker,shares\nVYRA,1\nVYRA,2', /duplicate/], ['ticker,shares\nVYRA,1.5', /whole number/],
    ['ticker,shares,cost\nVYRA,1,-4', /cost must/],
  ]) await assert.rejects(readPortfolioCsv(csv(contents)), error)
})
test('hypothetical scenario losses reconcile and simulation bands stay ordered', () => {
  const shock = scenarioResults(mockPortfolio, defaultScenario)
  assert.equal(shock.before - shock.after, shock.loss)
  assert.equal(shock.direct + shock.indirect, shock.loss)
  const run = simulatePaths(shock.before, { ...defaultPathConfig, count: 250 })
  assert.deepEqual(run.percentilePaths[0], Array(5).fill(shock.before))
  assert.ok(run.percentilePaths.every(row => row.every((n, i) => !i || n >= row[i - 1])))
  assert.equal(run.median, run.percentilePaths.at(-1)[2])
})
test('metric and risk badge retain meaningful text in server-rendered markup', () => {
  const markup = renderToStaticMarkup(createElement(Metric, { label: 'Risk score', value: '42/100', detail: 'Moderate · illustrative', icon: Activity, warning: true }))
  assert.match(markup, /<h2[^>]*>Risk score<\/h2>/)
  assert.match(markup, /Moderate · illustrative/)
  assert.match(renderToStaticMarkup(createElement(Badge, { tone: 'amber' }, 'Unavailable')), /Unavailable/)
})
test('desktop and drawer navigation keep the market and risk destinations', () => {
  const { default: Workspace, pageHash } = load('Workspace')
  const markup = renderToStaticMarkup(createElement(Workspace, {
    page: 'Stock Details', updated: new Date('2026-04-22T11:00:00Z'), initials: 'DI', alerts: [], stocks,
  }))
  for (const page of ['Dashboard', 'Companies', 'Stock Screener', 'Sector Heatmap', 'Market News', 'My Portfolio', 'Portfolio Analysis', 'Watchlists', 'Network', 'Simulator', 'Analytics', 'AI Risk Predictor', 'Monte Carlo', 'Reports', 'Model Performance', 'Data Coverage', 'Settings', 'Help', 'Profile']) {
    assert.ok(markup.split(`href="${pageHash(page)}"`).length >= 3, `${page} is available in both navigation layouts`)
  }
  assert.match(markup, /href="#companies"[^>]*aria-current="page"/)
  assert.match(markup, /Skip to content/)
})
test('shared text color pairs reach AA contrast in both themes', () => {
  const styles = readFileSync(path.resolve(__dirname, '../src/index.css'), 'utf8')
  function luminance(hex) {
    return hex.match(/[\da-f]{2}/gi).map(s => parseInt(s, 16) / 255)
      .map(s => s <= .04045 ? s / 12.92 : ((s + .055) / 1.055) ** 2.4)
      .reduce((sum, s, i) => sum + s * [.2126, .7152, .0722][i], 0)
  }
  for (const selector of [':root', "[data-theme='dark']"]) {
    const rules = styles.split(`${selector} {`)[1].split('}')[0]
    const colors = Object.fromEntries([...rules.matchAll(/--([\w-]+): #([\da-f]{6}|[\da-f]{3})(?![\da-f])/gi)].map(([, token, hex]) => [token, hex.length === 3 ? hex.replace(/./g, c => c.repeat(2)) : hex]))
    colors.white = 'ffffff'
    for (const [fg, bg] of [['ink', 'page'], ['muted', 'surface'], ['muted', 'depth'], ['muted', 'page'], ['primary', 'selected'], ['primary', 'surface'], ['white', 'button'], ['risk', 'risk-bg'], ['gain', 'gain-bg'], ['warn', 'warn-bg'], ['orange-risk', 'orange-bg'], ['ai', 'surface'], ['risk', 'depth'], ['gain', 'depth'], ['warn', 'depth']]) {
      const pair = [luminance(colors[fg]), luminance(colors[bg])].sort((a,b) => b - a)
      assert.ok((pair[0] + .05) / (pair[1] + .05) >= 4.5, `${selector} ${fg} on ${bg}`)
    }
  }
})

test('exchange quotes keep the selected venue and leave missing closes empty', () => {
  const { equity } = load('local')
  const listing = {
    id: 'INE002A01018', company: 'Reliance Industries Limited', nse: 'RELIANCE', bse: '500325',
    exchanges: ['NSE', 'BSE'], quotes: {
      NSE: { price: 1200, move: null, volume: 100, trend: [1200] },
      BSE: { price: 1190, move: -0.01, volume: 200, trend: [1202, 1190] },
    },
  }
  assert.equal(equity(listing).price, 1200)
  const bse = equity(listing, 'BSE')
  assert.equal(bse.quoteVenue, 'BSE')
  assert.equal(bse.price, 1190)
  assert.equal(bse.capCr, null)
  const missing = equity({ ...listing, quotes: { BSE: listing.quotes.BSE } }, 'NSE')
  assert.equal(missing.price, null)
  assert.equal(missing.quoteVenue, null)
  assert.deepEqual(missing.history, [])
})

test('portfolio stock picker ranks ticker matches and accepts partial names and exchange identifiers', () => {
  const { equity } = load('local')
  const { ExchangePortfolio, holdingSuggestions } = load('ExchangePortfolio')
  const base = { sector: 'Automobile', industry: 'Components', exchanges: ['NSE', 'BSE'], quotes: {} }
  const catalog = [
    equity({ ...base, id: 'INE000000001', isin: 'INE000000001', company: 'Motherson Sumi Wiring India Limited', nse: 'MSUMI', bse: '543498' }),
    equity({ ...base, id: 'INE775A01035', isin: 'INE775A01035', company: 'Samvardhana Motherson International Limited', nse: 'MOTHERSON', bse: '517334' }),
  ]
  assert.equal(holdingSuggestions(catalog, 'mother')[0].symbol, 'MOTHERSON')
  assert.equal(holdingSuggestions(catalog, 'samvardhana')[0].symbol, 'MOTHERSON')
  assert.equal(holdingSuggestions(catalog, '517334')[0].symbol, 'MOTHERSON')
  assert.equal(holdingSuggestions(catalog, 'INE775A01035')[0].symbol, 'MOTHERSON')
  assert.deepEqual(holdingSuggestions(catalog, 'missing security'), [])
  const markup = renderToStaticMarkup(createElement(ExchangePortfolio, {
    portfolio: { id: 'p', name: 'Portfolio', holdings: [] }, stocks: catalog,
    coverage: { venue_end: { NSE: '2026-12-24', BSE: '2026-12-24' } },
  }))
  assert.equal((markup.match(/role="combobox"/g) ?? []).length, 1)
  assert.doesNotMatch(markup, /Select a security/)
  assert.match(markup, /Add holding/)
})

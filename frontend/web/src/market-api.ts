import { validCatalog, validHistory, validStatements } from './api-contracts'
import type { DataCoverage, FinancialPeriod, Holding, NetworkSnapshot, PredictionRequest, PredictionResult, Scenario, ShockRequest, ShockResult } from './contracts'
import { dataConfig, type DataConfig } from './data-config'

export const marketMode = dataConfig.mode
type ReadEndpoint = 'sectors' | 'market/overview' | 'market/heatmap' | 'market/news' | 'relationships' | 'models/performance'
type WriteEndpoint = 'predict' | 'simulate/shock' | 'simulate/monte-carlo' | 'portfolio' | 'portfolio/analyze' | 'reports/generate'

export function createMarketApi(config: DataConfig, fetcher: typeof fetch = (...args) => fetch(...args)) {
  const request = async (path: `/api/${string}`, options?: RequestInit): Promise<unknown> => {
    if (config.mode === 'demo') throw new Error('Network requests are disabled in demo mode.')
    if (!config.baseUrl) throw new Error(config.error ?? 'The API is not configured.')
    const headers = new Headers(options?.headers)
    headers.set('Accept', 'application/json')
    if (options?.body) headers.set('Content-Type', 'application/json')
    const response = await fetcher(`${config.baseUrl}${path}`, { ...options, credentials: 'omit', headers })
    if (!response.ok) throw new Error(`The data service returned HTTP ${response.status}.`)
    try { return await response.json() }
    catch (error) {
      if (options?.signal?.aborted) throw error
      throw new Error('The data service did not return valid JSON.')
    }
  }
  // Future endpoints are intentionally not consumed by UI until their response schemas are validated.
  const post = (path: WriteEndpoint, body: object, signal?: AbortSignal) => request(`/api/${path}`, { method: 'POST', body: JSON.stringify(body), signal })
  return {
    async catalog(signal?: AbortSignal) {
      const result = await request('/api/stocks', { signal })
      if (!validCatalog(result)) throw new Error('The stock response does not match the agreed schema.')
      return result.map(({ pilotId: _pilot, ...stock }) => stock)
    },
    async stock(symbol: string, signal?: AbortSignal) {
      const result = await request(`/api/stocks/${encodeURIComponent(symbol)}`, { signal })
      const rows = [result]
      if (!validCatalog(rows)) throw new Error('The stock response does not match the agreed schema.')
      const { pilotId: _pilot, ...stock } = rows[0]
      return stock
    },
    async history(symbol: string, signal?: AbortSignal) {
      const result = await request(`/api/stocks/${encodeURIComponent(symbol)}/history`, { signal })
      if (!validHistory(result)) throw new Error('The price history response does not match the agreed schema.')
      return result
    },
    async financials(symbol: string, period: FinancialPeriod, signal?: AbortSignal) {
      const result = await request(`/api/stocks/${encodeURIComponent(symbol)}/financials?period=${period.toLowerCase()}`, { signal })
      if (!validStatements(result)) throw new Error('The financial statement response does not match the agreed schema.')
      return result
    },
    draft: {
      network: (symbol: string, signal?: AbortSignal) => request(`/api/network/${encodeURIComponent(symbol)}`, { signal }) as Promise<NetworkSnapshot>,
      coverage: (signal?: AbortSignal) => request('/api/data/coverage', { signal }) as Promise<DataCoverage>,
      shock: (body: ShockRequest, signal?: AbortSignal) => post('simulate/shock', body, signal) as Promise<ShockResult>,
      predict: (body: PredictionRequest, signal?: AbortSignal) => post('predict', body, signal) as Promise<PredictionResult>,
      read: (path: ReadEndpoint, signal?: AbortSignal) => request(`/api/${path}`, { signal }),
      submit: (path: WriteEndpoint, body: Scenario | Holding[] | Record<string, unknown>, signal?: AbortSignal) => post(path, body, signal),
    },
  }
}

export const marketApi = createMarketApi(dataConfig)

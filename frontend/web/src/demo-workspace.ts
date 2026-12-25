import type { Holding, Watchlist } from './contracts'
import { industrialPortfolio, mockPortfolio } from './risk-service'

export type WorkspacePortfolio = { id: string; name: string; holdings: Holding[]; market?: 'exchange' | 'demo' }
export const initialPortfolios: WorkspacePortfolio[] = [
  { id: 'core', name: 'Core portfolio', holdings: mockPortfolio },
  { id: 'industrial', name: 'Industrial sample', holdings: industrialPortfolio },
]
export const initialWatchlists: Watchlist[] = [
  { id: 'market', name: 'Market radar', symbols: ['VYRA', 'SURY', 'KAVR', 'ARUN'], alerts: { VYRA: { direction: 'above', target: 850 } } },
  { id: 'industrial', name: 'Industrial names', symbols: ['NEEL', 'TARA', 'NILA'], alerts: {} },
]
export const initialWatchlistEditor = {
  listId: 'market', addId: 'NEEL', alertId: 'VYRA', alertLevel: '850', pair: ['VYRA', 'SURY'],
}
export const sampleHoldingInput = { id: 'VYRA', shares: '10', cost: '' }
export const samplePredictionId = 'SURY'
export const samplePortfolioCsv = 'ticker,shares,cost\r\nVYRA,25,760\r\nSURY,10,\r\n'

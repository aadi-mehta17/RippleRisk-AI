export type Exchange = 'NSE' | 'BSE'
export type Stock = {
  id: string; symbol: string; name: string; sector: string; industry: string; exchanges: Exchange[]
  isin?: string; bseCode?: string; status: 'Active' | 'SME' | 'Suspended'
  price: number | null; move: number | null; capCr: number | null; volume: number | null
  risk: number | null; pe: number | null; revenueGrowth: number | null; profitGrowth: number | null; pb: number | null
  roe: number | null; debt: number | null; yield: number | null; volatility: number | null
  history: HistoricalPrice[]; pilotId?: string
  quoteVenue?: Exchange | null; trend?: number[]; price_days?: number
}
export type HistoricalPrice = { date: string; open: number; high: number; low: number; close: number; volume: number | null }
export type MarketIndex = { name: string; value: number; change: number; points: number[] }
export type NewsArticle = { id: string; headline: string; publisher: string; hoursAgo: number; companyId: string; sentiment: 'Positive' | 'Neutral' | 'Negative'; impact: 'High' | 'Moderate' | 'Low'; summary: string; scenario: ShockType }
export type DataCoverage = { directory: number; active: number; provisional: number; recent: number; dates: number; complete: number; period: string }
export type FinancialPeriod = 'Annual' | 'Quarterly'
export type StatementRow = { date: string; revenueCr: number | null; operatingProfitCr: number | null; netIncomeCr: number | null }
export type PriceThreshold = { direction: 'above' | 'below'; target: number }
export type Watchlist = { id: string; name: string; symbols: string[]; alerts: Record<string, PriceThreshold> }

export type Company = { id: string; name: string; sector: string; exchange: Exchange; price: number; x: number; y: number }
export type Holding = { id: string; shares: number; cost?: number }
export type Link = { id: string; from: string; to: string; type: 'Supply' | 'Credit' | 'Customer'; weight: number; verified: boolean }
export type ShockType = 'Price crash' | 'Production shutdown' | 'Supply disruption' | 'Rate rise' | 'Commodity price rise' | 'Sector decline' | 'Recession' | 'Bankruptcy'
export type Scenario = { origin: string; type: ShockType; severity: number; duration: number; depth: number }
export type Impact = { id: string; step: number; stress: number; link?: Link }

// Proposed contracts for future backend adapters; not yet requested by the UI.
export type NetworkSnapshot = {
  companies: Company[]; links: Link[];
  correlations: { id: string; from: string; to: string; coefficient: number }[];
  evidence: { linkId: string; claim: string; source: string; year: number | null }[];
}
export type ShockRequest = { scenario: Scenario; holdings: Holding[] }
export type ShockResult = { impacts: Impact[]; portfolioLoss: number }
export type PredictionRequest = { symbol: string; horizonDays: number; scenario: string }
export type PredictionResult = {
  probability: number; modelVersion: string; asOf: string;
  factors: { title: string; signal: string; weight: number }[];
}

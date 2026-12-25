export type DataConfig = { mode: 'demo' } | { mode: 'api'; baseUrl: string | null; error?: string }

export function resolveDataConfig(rawMode?: string, rawBase?: string): DataConfig {
  const mode = rawMode?.trim(), base = rawBase?.trim()
  if (mode === 'demo' || (!mode && !base)) return { mode: 'demo' }
  if (mode && mode !== 'api') return { mode: 'api', baseUrl: null, error: 'Set VITE_DATA_MODE to demo or api.' }
  if (!base) return { mode: 'api', baseUrl: null, error: 'Set VITE_API_BASE_URL to connect the stock research API.' }
  try {
    const url = new URL(base)
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash) throw new Error()
    return { mode: 'api', baseUrl: `${url.origin}${url.pathname.replace(/\/+$/, '')}` }
  } catch {
    return { mode: 'api', baseUrl: null, error: 'VITE_API_BASE_URL must be a public HTTP(S) base URL without credentials, a query, or a fragment.' }
  }
}

export const dataConfig = resolveDataConfig(import.meta.env.VITE_DATA_MODE, import.meta.env.VITE_API_BASE_URL)

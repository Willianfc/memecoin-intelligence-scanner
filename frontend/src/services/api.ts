/** Cliente REST da API MIS. */

import type {
  AlertRow,
  Candle,
  ChainRow,
  MLStatus,
  OpportunityRow,
  OverviewStats,
  PaperAccount,
  PaperPosition,
  PaperTrade,
  SecurityCheck,
  SignalOut,
  Snapshot,
  Strategy,
  TokenDetail,
  TokenListItem,
  WalletRow,
} from '@/types/api'

const BASE = '/api/v1'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, init)
  if (!resp.ok) {
    throw new Error(`API ${resp.status}: ${path}`)
  }
  return resp.json() as Promise<T>
}

const qs = (params: Record<string, string | number | undefined>) => {
  const p = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined) p.set(k, String(v))
  })
  const s = p.toString()
  return s ? `?${s}` : ''
}

export const api = {
  overview: () => request<OverviewStats>('/overview'),

  tokens: (params?: {
    chain?: string
    min_score?: number
    security_status?: string
    order_by?: string
    limit?: number
  }) => request<TokenListItem[]>(`/tokens${qs(params ?? {})}`),

  opportunities: (params?: { chain?: string; min_score?: number; limit?: number }) =>
    request<OpportunityRow[]>(`/tokens/opportunities${qs(params ?? {})}`),

  newTokens: (params?: { hours?: number; limit?: number }) =>
    request<TokenListItem[]>(`/tokens/new${qs(params ?? {})}`),

  tokenDetail: (id: number) => request<TokenDetail>(`/tokens/${id}`),

  tokenSnapshots: (id: number, hours = 24) =>
    request<Snapshot[]>(`/tokens/${id}/snapshots?hours=${hours}`),

  tokenCandles: (id: number, timeframe = 'minute', limit = 500) =>
    request<Candle[]>(`/tokens/${id}/candles?timeframe=${timeframe}&limit=${limit}`),

  tokenScoreHistory: (id: number) =>
    request<Array<{ ts: string; score: number; adjusted_score: number; data_confidence: number }>>(
      `/tokens/${id}/score-history`,
    ),

  signals: (params?: { strategy_id?: number; token_id?: number; hours?: number }) =>
    request<SignalOut[]>(`/signals${qs(params ?? {})}`),

  strategies: () => request<Strategy[]>('/strategies'),
  updateStrategy: (id: number, body: { enabled?: boolean; params?: Record<string, unknown> }) =>
    request<Strategy>(`/strategies/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  paperAccounts: () => request<PaperAccount[]>('/paper/accounts'),
  paperPositions: (status?: string) =>
    request<PaperPosition[]>(`/paper/positions${status ? `?status=${status}` : ''}`),
  paperTrades: (strategyId?: number) =>
    request<PaperTrade[]>(`/paper/trades${strategyId ? `?strategy_id=${strategyId}` : ''}`),
  paperSummary: () =>
    request<
      Array<{
        strategy_id: number
        total_trades: number
        realized_pnl_usd: number
        win_rate: number | null
        avg_pnl_pct: number | null
      }>
    >('/paper/summary'),

  wallets: (smartOnly = false) =>
    request<WalletRow[]>(`/wallets${smartOnly ? '?smart_only=true' : ''}`),

  alerts: (params?: { alert_type?: string; severity?: string; limit?: number }) =>
    request<AlertRow[]>(`/alerts${qs(params ?? {})}`),

  securityOverview: () => request<Record<string, number>>('/security'),
  tokenSecurity: (id: number) => request<SecurityCheck[]>(`/security/${id}`),

  backtests: () =>
    request<
      Array<{
        id: number
        strategy_id: number
        status: string
        status_message: string | null
        created_at: string
      }>
    >('/backtests'),

  mlStatus: () => request<MLStatus>('/ml/status'),

  // Admin (requer token)
  adminChains: (token: string) =>
    request<ChainRow[]>('/admin/chains', {
      headers: { 'X-Admin-Token': token },
    }),
  adminIntegrations: (token: string) =>
    request<Record<string, Record<string, unknown>>>('/admin/integrations', {
      headers: { 'X-Admin-Token': token },
    }),
  adminApiUsage: (token: string) =>
    request<Record<string, { ok: number; fail: number }>>('/admin/api-usage', {
      headers: { 'X-Admin-Token': token },
    }),
  adminSettings: (token: string) =>
    request<Record<string, unknown>>('/admin/settings', {
      headers: { 'X-Admin-Token': token },
    }),
  adminLogs: (token: string) =>
    request<
      Array<{
        level: string
        component: string
        message: string
        created_at: string
      }>
    >('/admin/logs', { headers: { 'X-Admin-Token': token } }),
  updateChain: (token: string, chainId: string, body: { enabled?: boolean }) =>
    request(`/admin/chains/${chainId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json', 'X-Admin-Token': token },
      body: JSON.stringify(body),
    }),
}

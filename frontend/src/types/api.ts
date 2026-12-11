/** Tipos espelhando os schemas da API backend. */

export interface TokenListItem {
  id: number
  chain_id: string
  address: string
  name: string | null
  symbol: string | null
  image_url: string | null
  discovered_at: string
  pair_created_at: string | null
  age_minutes: number | null
  last_price_usd: number | null
  last_market_cap: number | null
  last_liquidity_usd: number | null
  last_volume_24h: number | null
  last_opportunity_score: number | null
  last_data_confidence: number | null
  security_status: string | null
  smart_money_count: number
  collect_priority: number
  dex_id: string | null
  pair_address: string | null
  dexscreener_url: string | null
  explorer_url: string | null
}

export interface OpportunityRow extends TokenListItem {
  volume_m5: number | null
  volume_h1: number | null
  volume_acceleration: number | null
  buy_pressure: number | null
  buy_pressure_is_approx: boolean
  unique_buyers_m5: number | null
  price_change_m5: number | null
  price_change_h1: number | null
  price_change_24h: number | null
  score_classification: string | null
  strategy_signal: string | null
}

export interface ScoreDetail {
  token_id: number
  score: number
  adjusted_score: number
  classification: string
  data_confidence: number
  security_score: number | null
  manipulation_risk: number | null
  explanation: string | null
  missing_fields: string[] | null
  breakdown: Record<string, unknown> | null
  calculated_at: string
}

export interface SecurityCheck {
  id: number
  token_id: number
  status: string
  score: number | null
  is_honeypot: boolean | null
  can_sell: boolean | null
  has_mint_authority: boolean | null
  has_freeze_authority: boolean | null
  has_blacklist: boolean | null
  is_proxy_upgradable: boolean | null
  buy_tax_pct: number | null
  sell_tax_pct: number | null
  lp_locked: boolean | null
  top10_holders_pct: number | null
  flags: string[] | null
  providers_used: string[] | null
  checked_at: string
}

export interface TokenDetail {
  token: TokenListItem
  score: ScoreDetail | null
  security: SecurityCheck | null
  pairs: Array<{
    pair_address: string
    dex_id: string | null
    liquidity_usd: number | null
    is_primary: boolean
    url: string | null
  }>
  signals: SignalOut[]
}

export interface SignalOut {
  id: number
  strategy_id: number
  token_id: number
  signal_type: string
  opportunity_score: number | null
  price_usd: number | null
  reason: string | null
  context: Record<string, unknown> | null
  acted_on: boolean
  created_at: string
}

export interface Candle {
  ts: string
  open: number | null
  high: number | null
  low: number | null
  close: number | null
  volume_usd: number | null
}

export interface Snapshot {
  price_usd: number | null
  market_cap: number | null
  liquidity_usd: number | null
  volume_m5: number | null
  volume_h1: number | null
  volume_24h: number | null
  buys_m5: number | null
  sells_m5: number | null
  price_change_m5: number | null
  price_change_h1: number | null
  price_change_24h: number | null
  collected_at: string
}

export interface PaperAccount {
  id: number
  strategy_id: number
  name: string
  starting_balance_usd: number
  balance_usd: number
  realized_pnl_usd: number
  open_positions_value_usd: number
  open_positions: number
  total_trades: number
}

export interface PaperPosition {
  id: number
  account_id: number
  token_id: number
  strategy_id: number
  status: string
  entry_price_usd: number | null
  entry_value_usd: number
  current_price_usd: number | null
  unrealized_pnl_usd: number | null
  realized_pnl_usd: number | null
  pnl_pct: number | null
  close_reason: string | null
  opened_at: string
  closed_at: string | null
  token_symbol: string | null
  token_address: string | null
  chain_id: string | null
}

export interface PaperTrade {
  id: number
  account_id: number
  strategy_id: number
  token_symbol: string | null
  chain_id: string | null
  entry_price_usd: number | null
  exit_price_usd: number | null
  invested_usd: number
  returned_usd: number | null
  pnl_usd: number | null
  pnl_pct: number | null
  total_fees_usd: number
  hold_minutes: number | null
  close_reason: string | null
  mfe_pct: number | null
  mae_pct: number | null
  closed_at: string
}

export interface Strategy {
  id: number
  key: string
  name: string
  description: string | null
  enabled: boolean
  params: Record<string, unknown> | null
  open_positions: number
  total_signals: number
  total_trades: number
  realized_pnl_usd: number
}

export interface WalletRow {
  id: number
  chain_id: string
  address: string
  label: string | null
  is_smart_money: boolean
  smart_score: number | null
  sample_size: number
  closed_trades: number | null
  realized_pnl_usd: number | null
  win_rate: number | null
  profit_factor: number | null
  roi_pct: number | null
}

export interface AlertRow {
  id: number
  alert_type: string
  severity: string
  title: string
  message: string
  token_id: number | null
  context: Record<string, unknown> | null
  acknowledged: boolean
  created_at: string
}

export interface WorkerStatus {
  name: string
  interval_sec: number
  running: boolean
  last_run_at: string | null
  last_error: string | null
  run_count: number
}

export interface OverviewStats {
  total_tokens: number
  active_chains: number
  new_tokens_1h: number
  new_tokens_24h: number
  opportunities: number
  rejected_tokens: number
  insufficient_data: number
  tokens_with_smart_money: number
  open_positions: number
  virtual_pnl_usd: number
  last_update: string | null
  workers: WorkerStatus[]
  providers: Record<string, unknown>
}

export interface ChainRow {
  id: number
  chain_id: string
  name: string
  chain_type: string
  native_chain_id: number | null
  enabled: boolean
  verified: boolean
  explorer_url: string | null
}

export interface MLStatus {
  enabled: boolean
  reason: string
  snapshots_collected: number
  feature_rows: number
  predictions: number
  models: Array<{
    name: string
    version: string
    target: string
    is_active: boolean
    trained_on_samples: number
  }>
  minimum_samples_required: number
}

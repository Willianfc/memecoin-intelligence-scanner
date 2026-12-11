/** Página individual do token — seção 19 do spec. */

import { useQuery } from '@tanstack/react-query'
import { format } from 'date-fns'
import { ExternalLink } from 'lucide-react'
import { useParams } from 'react-router-dom'
import {
  Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis,
} from 'recharts'

import {
  Badge, Card, EmptyState, Loading, ScoreBadge, SecurityBadge, StatCard,
} from '@/components/ui'
import {
  fmtAge, fmtDateTime, fmtPct, fmtPrice, fmtTime, fmtUSD, pnlColor, shortAddr,
} from '@/lib/format'
import { api } from '@/services/api'

export default function TokenDetailPage() {
  const { id } = useParams<{ id: string }>()
  const tokenId = Number(id)

  const { data: detail, isLoading } = useQuery({
    queryKey: ['token', tokenId],
    queryFn: () => api.tokenDetail(tokenId),
    refetchInterval: 15_000,
  })
  const { data: candles } = useQuery({
    queryKey: ['token-candles', tokenId],
    queryFn: () => api.tokenCandles(tokenId, 'minute', 300),
    refetchInterval: 30_000,
  })
  const { data: snapshots } = useQuery({
    queryKey: ['token-snaps', tokenId],
    queryFn: () => api.tokenSnapshots(tokenId, 24),
    refetchInterval: 30_000,
  })
  const { data: scoreHistory } = useQuery({
    queryKey: ['token-score-hist', tokenId],
    queryFn: () => api.tokenScoreHistory(tokenId),
    refetchInterval: 60_000,
  })

  if (isLoading || !detail) return <Loading />
  const { token, score, security, pairs, signals } = detail

  const priceSeries = (snapshots ?? [])
    .filter((s) => s.price_usd !== null)
    .map((s) => ({
      t: format(new Date(s.collected_at), 'HH:mm'),
      price: s.price_usd,
      mcap: s.market_cap,
      liq: s.liquidity_usd,
      vol: s.volume_m5,
    }))

  const candleSeries = (candles ?? []).map((c) => ({
    t: format(new Date(c.ts), 'HH:mm'),
    close: c.close,
    volume: c.volume_usd,
  }))

  const scoreSeries = (scoreHistory ?? []).map((s) => ({
    t: format(new Date(s.ts), 'HH:mm'),
    score: s.adjusted_score,
  }))

  const breakdown = (score?.breakdown ?? {}) as Record<string, unknown>
  const technicals = (breakdown.technical ?? {}) as Record<string, unknown>

  return (
    <div className="space-y-4 p-6">
      {/* Header */}
      <div className="flex flex-wrap items-center gap-3">
        <div>
          <h1 className="text-xl font-bold">
            {token.symbol ?? shortAddr(token.address)}
            {token.name && <span className="ml-2 text-sm font-normal text-muted">{token.name}</span>}
          </h1>
          <div className="mt-1 flex items-center gap-2 text-xs text-muted">
            <Badge>{token.chain_id}</Badge>
            <span className="font-mono">{shortAddr(token.address)}</span>
            <span>idade {fmtAge(token.age_minutes)}</span>
            {token.dexscreener_url && (
              <a href={token.dexscreener_url} target="_blank" rel="noreferrer" className="text-primary hover:underline">
                DexScreener <ExternalLink className="inline h-3 w-3" />
              </a>
            )}
            {token.explorer_url && (
              <a href={token.explorer_url} target="_blank" rel="noreferrer" className="text-primary hover:underline">
                Explorer <ExternalLink className="inline h-3 w-3" />
              </a>
            )}
          </div>
        </div>
        <div className="ml-auto flex items-center gap-3">
          <SecurityBadge status={token.security_status} />
          <ScoreBadge score={token.last_opportunity_score} confidence={token.last_data_confidence} />
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-6">
        <StatCard title="Preço" value={fmtPrice(token.last_price_usd)} />
        <StatCard title="Market Cap" value={fmtUSD(token.last_market_cap)} />
        <StatCard title="Liquidez" value={fmtUSD(token.last_liquidity_usd)} />
        <StatCard title="Volume 24h" value={fmtUSD(token.last_volume_24h)} />
        <StatCard title="Smart Money" value={token.smart_money_count || '—'} />
        <StatCard
          title="Confiança dados"
          value={
            token.last_data_confidence !== null
              ? `${((token.last_data_confidence ?? 0) * 100).toFixed(0)}%`
              : '—'
          }
        />
      </div>

      {/* Explicação do score */}
      {score?.explanation && (
        <Card className="border-primary/30">
          <h2 className="mb-1 text-sm font-semibold text-primary">Por que este score?</h2>
          <p className="text-sm text-slate-300">{score.explanation}</p>
          {score.missing_fields && score.missing_fields.length > 0 && (
            <p className="mt-1 text-xs text-muted">
              Campos sem dados: {score.missing_fields.join(', ')}
            </p>
          )}
        </Card>
      )}

      {/* Gráficos */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-2 text-sm font-semibold">Preço (candles 1m — dados reais)</h2>
          {candleSeries.length > 2 ? (
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={candleSeries}>
                <CartesianGrid stroke="#232b3a" strokeDasharray="3 3" />
                <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 10, fill: '#64748b' }} domain={['auto', 'auto']} />
                <Tooltip
                  contentStyle={{ background: '#1a2130', border: '1px solid #232b3a', fontSize: 12 }}
                />
                <Line type="monotone" dataKey="close" stroke="#22d3ee" dot={false} strokeWidth={1.5} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="Candles ainda não coletados para este token." />
          )}
        </Card>

        <Card>
          <h2 className="mb-2 text-sm font-semibold">Preço (snapshots)</h2>
          {priceSeries.length > 2 ? (
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={priceSeries}>
                <CartesianGrid stroke="#232b3a" strokeDasharray="3 3" />
                <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 10, fill: '#64748b' }} domain={['auto', 'auto']} />
                <Tooltip
                  contentStyle={{ background: '#1a2130', border: '1px solid #232b3a', fontSize: 12 }}
                />
                <Area type="monotone" dataKey="price" stroke="#22d3ee" fill="#22d3ee22" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="Snapshots insuficientes ainda." />
          )}
        </Card>

        <Card>
          <h2 className="mb-2 text-sm font-semibold">Liquidez & Market Cap</h2>
          {priceSeries.length > 2 ? (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={priceSeries}>
                <CartesianGrid stroke="#232b3a" strokeDasharray="3 3" />
                <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 10, fill: '#64748b' }} />
                <Tooltip
                  contentStyle={{ background: '#1a2130', border: '1px solid #232b3a', fontSize: 12 }}
                />
                <Line type="monotone" dataKey="liq" stroke="#22c55e" dot={false} name="Liquidez" />
                <Line type="monotone" dataKey="mcap" stroke="#f59e0b" dot={false} name="MCap" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="Histórico insuficiente." />
          )}
        </Card>

        <Card>
          <h2 className="mb-2 text-sm font-semibold">Opportunity Score (histórico)</h2>
          {scoreSeries.length > 2 ? (
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={scoreSeries}>
                <CartesianGrid stroke="#232b3a" strokeDasharray="3 3" />
                <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#64748b' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#64748b' }} />
                <Tooltip
                  contentStyle={{ background: '#1a2130', border: '1px solid #232b3a', fontSize: 12 }}
                />
                <Area type="monotone" dataKey="score" stroke="#a78bfa" fill="#a78bfa22" />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <EmptyState message="Score ainda não calculado — aguardando ciclos." />
          )}
        </Card>
      </div>

      {/* Técnicos + Segurança + Sinais */}
      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <h2 className="mb-2 text-sm font-semibold">Indicadores técnicos</h2>
          <dl className="space-y-1 text-sm">
            {(
              [
                ['EMA 9', technicals.ema9],
                ['EMA 21', technicals.ema21],
                ['EMA 50', technicals.ema50],
                ['RSI', technicals.rsi],
                ['ATR', technicals.atr],
                ['VWAP', technicals.vwap],
                ['Volatilidade', technicals.realized_volatility],
              ] as Array<[string, unknown]>
            ).map(([label, v]) => (
              <div key={label as string} className="flex justify-between">
                <dt className="text-muted">{label}</dt>
                <dd className="font-mono">
                  {typeof v === 'number' ? v.toFixed(6) : '—'}
                </dd>
              </div>
            ))}
            <div className="flex justify-between">
              <dt className="text-muted">Rompimento</dt>
              <dd>{technicals.breakout === true ? <Badge variant="up">Sim</Badge> : '—'}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-muted">Candles usados</dt>
              <dd className="font-mono">{String(technicals.candles_used ?? 0)}</dd>
            </div>
          </dl>
        </Card>

        <Card>
          <h2 className="mb-2 text-sm font-semibold">Análise de segurança</h2>
          {security ? (
            <dl className="space-y-1 text-sm">
              <div className="flex justify-between">
                <dt className="text-muted">Status</dt>
                <dd><SecurityBadge status={security.status} /></dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted">Score</dt>
                <dd className="font-mono">{security.score?.toFixed(0) ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted">Honeypot</dt>
                <dd>{security.is_honeypot === null ? '—' : security.is_honeypot ? '⚠️ Sim' : 'Não'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted">Taxa venda</dt>
                <dd className="font-mono">{security.sell_tax_pct !== null ? `${security.sell_tax_pct}%` : '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted">Verificado em</dt>
                <dd className="text-xs">{fmtDateTime(security.checked_at)}</dd>
              </div>
              {security.flags && security.flags.length > 0 && (
                <div className="mt-2">
                  <dt className="mb-1 text-muted">Alertas:</dt>
                  {security.flags.map((f, i) => (
                    <dd key={i} className="text-xs text-warn">• {f}</dd>
                  ))}
                </div>
              )}
            </dl>
          ) : (
            <EmptyState message="Verificação de segurança ainda não executada." />
          )}
        </Card>

        <Card>
          <h2 className="mb-2 text-sm font-semibold">Sinais de estratégias</h2>
          {signals.length ? (
            <div className="space-y-2">
              {signals.slice(0, 8).map((s) => (
                <div key={s.id} className="rounded border border-border bg-surface2 p-2 text-xs">
                  <div className="flex justify-between">
                    <Badge variant={s.signal_type === 'entry' ? 'up' : 'down'}>{s.signal_type}</Badge>
                    <span className="text-muted">{fmtTime(s.created_at)}</span>
                  </div>
                  <p className="mt-1 text-slate-300">{s.reason}</p>
                  <p className="mt-0.5 text-muted">preço {fmtPrice(s.price_usd)}</p>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState message="Nenhum sinal emitido para este token." />
          )}
        </Card>
      </div>

      {/* Pools */}
      <Card>
        <h2 className="mb-2 text-sm font-semibold">Pools ({pairs.length})</h2>
        {pairs.length ? (
          <table className="w-full text-left text-xs">
            <thead className="text-muted">
              <tr>
                <th className="py-1">DEX</th>
                <th>Pool</th>
                <th>Liquidez</th>
                <th>Primária</th>
                <th></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {pairs.map((p) => (
                <tr key={p.pair_address}>
                  <td className="py-1">{p.dex_id ?? '—'}</td>
                  <td className="font-mono">{shortAddr(p.pair_address)}</td>
                  <td className="font-mono">{fmtUSD(p.liquidity_usd)}</td>
                  <td>{p.is_primary ? <Badge variant="primary">sim</Badge> : ''}</td>
                  <td>
                    {p.url && (
                      <a href={p.url} target="_blank" rel="noreferrer">
                        <ExternalLink className="h-3.5 w-3.5 text-primary" />
                      </a>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <EmptyState message="Nenhuma pool registrada." />
        )}
      </Card>
    </div>
  )
}

/** Tabela de oportunidades — seção 17 do spec.

Colunas: ranking, token, chain, DEX, idade, mcap, preço, liquidez,
vol 5m/1h/24h, aceleração, pressão compradora, compradores, smart money,
variação 5m/1h, security score, opportunity score, confiança, estratégia,
links DexScreener/explorer. Ordenação e filtros em todas as colunas.
*/

import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowDown, ArrowUp, ExternalLink } from 'lucide-react'

import { Badge, ScoreBadge, SecurityBadge } from '@/components/ui'
import {
  fmtAge, fmtMult, fmtPct, fmtPrice, fmtUSD, pnlColor, shortAddr,
} from '@/lib/format'
import type { OpportunityRow } from '@/types/api'

type SortKey = keyof OpportunityRow | 'rank'

const COLUMNS: Array<{ key: SortKey; label: string; num?: boolean }> = [
  { key: 'rank', label: '#' },
  { key: 'symbol', label: 'Token' },
  { key: 'chain_id', label: 'Chain' },
  { key: 'dex_id', label: 'DEX' },
  { key: 'age_minutes', label: 'Idade', num: true },
  { key: 'last_market_cap', label: 'MCap', num: true },
  { key: 'last_price_usd', label: 'Preço', num: true },
  { key: 'last_liquidity_usd', label: 'Liquidez', num: true },
  { key: 'volume_m5', label: 'Vol 5m', num: true },
  { key: 'volume_h1', label: 'Vol 1h', num: true },
  { key: 'last_volume_24h', label: 'Vol 24h', num: true },
  { key: 'volume_acceleration', label: 'Acel.', num: true },
  { key: 'buy_pressure', label: 'Pressão', num: true },
  { key: 'unique_buyers_m5', label: 'Compr.', num: true },
  { key: 'smart_money_count', label: 'Smart', num: true },
  { key: 'price_change_m5', label: 'Δ5m', num: true },
  { key: 'price_change_h1', label: 'Δ1h', num: true },
  { key: 'security_status', label: 'Segurança' },
  { key: 'last_opportunity_score', label: 'Score', num: true },
  { key: 'last_data_confidence', label: 'Conf.', num: true },
  { key: 'strategy_signal', label: 'Estratégia' },
]

export default function OpportunityTable({ rows }: { rows: OpportunityRow[] }) {
  const [sortKey, setSortKey] = useState<SortKey>('last_opportunity_score')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc')
  const [filter, setFilter] = useState('')
  const [chainFilter, setChainFilter] = useState('')
  const [minScore, setMinScore] = useState('')

  const chains = useMemo(
    () => [...new Set(rows.map((r) => r.chain_id))].sort(),
    [rows],
  )

  const filtered = useMemo(() => {
    let out = rows
    if (filter) {
      const f = filter.toLowerCase()
      out = out.filter(
        (r) =>
          r.symbol?.toLowerCase().includes(f) ||
          r.name?.toLowerCase().includes(f) ||
          r.address.toLowerCase().includes(f),
      )
    }
    if (chainFilter) out = out.filter((r) => r.chain_id === chainFilter)
    if (minScore) {
      const min = parseFloat(minScore)
      out = out.filter((r) => (r.last_opportunity_score ?? 0) >= min)
    }
    return out
  }, [rows, filter, chainFilter, minScore])

  const sorted = useMemo(() => {
    const copy = [...filtered]
    copy.sort((a, b) => {
      const va = a[sortKey as keyof OpportunityRow]
      const vb = b[sortKey as keyof OpportunityRow]
      if (va === null || va === undefined) return 1
      if (vb === null || vb === undefined) return -1
      if (typeof va === 'number' && typeof vb === 'number') {
        return sortDir === 'asc' ? va - vb : vb - va
      }
      return sortDir === 'asc'
        ? String(va).localeCompare(String(vb))
        : String(vb).localeCompare(String(va))
    })
    return copy
  }, [filtered, sortKey, sortDir])

  const toggleSort = (key: SortKey) => {
    if (key === 'rank') return
    if (key === sortKey) setSortDir(sortDir === 'asc' ? 'desc' : 'asc')
    else {
      setSortKey(key)
      setSortDir('desc')
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        <input
          className="rounded border border-border bg-surface2 px-3 py-1.5 text-sm outline-none focus:border-primary"
          placeholder="Filtrar por símbolo, nome ou endereço…"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
        <select
          className="rounded border border-border bg-surface2 px-2 py-1.5 text-sm"
          value={chainFilter}
          onChange={(e) => setChainFilter(e.target.value)}
        >
          <option value="">Todas as chains</option>
          {chains.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <input
          className="w-32 rounded border border-border bg-surface2 px-3 py-1.5 text-sm outline-none focus:border-primary"
          placeholder="Score mínimo"
          type="number"
          value={minScore}
          onChange={(e) => setMinScore(e.target.value)}
        />
        <span className="ml-auto self-center text-xs text-muted">
          {sorted.length} tokens
        </span>
      </div>

      <div className="overflow-x-auto rounded-lg border border-border">
        <table className="w-full text-left text-[12px]">
          <thead className="bg-surface2 text-muted">
            <tr>
              {COLUMNS.map((col) => (
                <th
                  key={col.key}
                  onClick={() => toggleSort(col.key)}
                  className="cursor-pointer whitespace-nowrap px-2 py-2 font-medium hover:text-slate-200"
                >
                  <span className="inline-flex items-center gap-1">
                    {col.label}
                    {sortKey === col.key &&
                      (sortDir === 'asc' ? (
                        <ArrowUp className="h-3 w-3" />
                      ) : (
                        <ArrowDown className="h-3 w-3" />
                      ))}
                  </span>
                </th>
              ))}
              <th className="px-2 py-2">Links</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {sorted.map((t, i) => (
              <tr key={t.id} className="bg-surface hover:bg-surface2">
                <td className="px-2 py-1.5 text-muted">{i + 1}</td>
                <td className="px-2 py-1.5">
                  <Link
                    to={`/token/${t.id}`}
                    className="font-medium text-primary hover:underline"
                  >
                    {t.symbol ?? shortAddr(t.address)}
                  </Link>
                  {t.name && t.symbol && (
                    <div className="max-w-[120px] truncate text-[10px] text-muted">
                      {t.name}
                    </div>
                  )}
                </td>
                <td className="px-2 py-1.5">
                  <Badge>{t.chain_id}</Badge>
                </td>
                <td className="px-2 py-1.5 text-muted">{t.dex_id ?? '—'}</td>
                <td className="px-2 py-1.5 font-mono">{fmtAge(t.age_minutes)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtUSD(t.last_market_cap)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtPrice(t.last_price_usd)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtUSD(t.last_liquidity_usd)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtUSD(t.volume_m5)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtUSD(t.volume_h1)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtUSD(t.last_volume_24h)}</td>
                <td className="px-2 py-1.5 font-mono">{fmtMult(t.volume_acceleration)}</td>
                <td className="px-2 py-1.5 font-mono">
                  {t.buy_pressure !== null && t.buy_pressure !== undefined
                    ? `${(t.buy_pressure * 100).toFixed(0)}%`
                    : '—'}
                  {t.buy_pressure_is_approx && t.buy_pressure !== null && (
                    <span className="text-[9px] text-muted" title="aprox. por contagem">*</span>
                  )}
                </td>
                <td className="px-2 py-1.5 font-mono">{t.unique_buyers_m5 ?? '—'}</td>
                <td className="px-2 py-1.5 font-mono">
                  {t.smart_money_count > 0 ? (
                    <Badge variant="primary">{t.smart_money_count}</Badge>
                  ) : (
                    '—'
                  )}
                </td>
                <td className={`px-2 py-1.5 font-mono ${pnlColor(t.price_change_m5)}`}>
                  {fmtPct(t.price_change_m5)}
                </td>
                <td className={`px-2 py-1.5 font-mono ${pnlColor(t.price_change_h1)}`}>
                  {fmtPct(t.price_change_h1)}
                </td>
                <td className="px-2 py-1.5">
                  <SecurityBadge status={t.security_status} />
                </td>
                <td className="px-2 py-1.5">
                  <ScoreBadge
                    score={t.last_opportunity_score}
                    confidence={t.last_data_confidence}
                  />
                </td>
                <td className="px-2 py-1.5 font-mono text-muted">
                  {t.last_data_confidence !== null && t.last_data_confidence !== undefined
                    ? `${(t.last_data_confidence * 100).toFixed(0)}%`
                    : '—'}
                </td>
                <td className="px-2 py-1.5 text-[10px] text-muted">
                  {t.strategy_signal ?? '—'}
                </td>
                <td className="px-2 py-1.5">
                  <div className="flex gap-1">
                    {t.dexscreener_url && (
                      <a href={t.dexscreener_url} target="_blank" rel="noreferrer" title="DexScreener">
                        <ExternalLink className="h-3.5 w-3.5 text-primary" />
                      </a>
                    )}
                    {t.explorer_url && (
                      <a href={t.explorer_url} target="_blank" rel="noreferrer" title="Explorer">
                        <ExternalLink className="h-3.5 w-3.5 text-muted" />
                      </a>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {sorted.length === 0 && (
          <div className="p-8 text-center text-sm text-muted">
            Nenhum token corresponde aos filtros — aguardando coleta de dados.
          </div>
        )}
      </div>
    </div>
  )
}

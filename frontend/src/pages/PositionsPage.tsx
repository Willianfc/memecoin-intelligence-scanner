/** Posições Abertas — paper trading em tempo real. */

import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { Badge, Card, EmptyState, Loading } from '@/components/ui'
import { fmtPct, fmtPrice, fmtTime, fmtUSD, pnlColor, shortAddr } from '@/lib/format'
import { api } from '@/services/api'

export default function PositionsPage() {
  const { data: positions, isLoading } = useQuery({
    queryKey: ['positions-open'],
    queryFn: () => api.paperPositions('open'),
    refetchInterval: 10_000,
  })
  const { data: strategies } = useQuery({
    queryKey: ['strategies'],
    queryFn: api.strategies,
  })

  const stratName = (id: number) =>
    strategies?.find((s) => s.id === id)?.name ?? `BOT ${id}`

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Posições Abertas</h1>
        <p className="text-sm text-muted">Posições virtuais gerenciadas com dados reais.</p>
      </div>

      {positions?.length ? (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-left text-xs">
            <thead className="bg-surface2 text-muted">
              <tr>
                <th className="px-3 py-2">Token</th>
                <th>Chain</th>
                <th>Estratégia</th>
                <th>Entrada</th>
                <th>Atual</th>
                <th>Investido</th>
                <th>PnL não realizado</th>
                <th>Variação</th>
                <th>Aberta</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {positions.map((p) => (
                <tr key={p.id} className="bg-surface hover:bg-surface2">
                  <td className="px-3 py-2">
                    <Link to={`/token/${p.token_id}`} className="text-primary hover:underline">
                      {p.token_symbol ?? shortAddr(p.token_address)}
                    </Link>
                  </td>
                  <td><Badge>{p.chain_id}</Badge></td>
                  <td className="text-muted">{stratName(p.strategy_id)}</td>
                  <td className="font-mono">{fmtPrice(p.entry_price_usd)}</td>
                  <td className="font-mono">{fmtPrice(p.current_price_usd)}</td>
                  <td className="font-mono">{fmtUSD(p.entry_value_usd)}</td>
                  <td className={`font-mono ${pnlColor(p.unrealized_pnl_usd)}`}>
                    {fmtUSD(p.unrealized_pnl_usd)}
                  </td>
                  <td className={`font-mono ${pnlColor(p.pnl_pct)}`}>{fmtPct(p.pnl_pct)}</td>
                  <td className="text-muted">{fmtTime(p.opened_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyState message="Nenhuma posição aberta — os robôs abrem posições quando sinais válidos aparecem." />
      )}
    </div>
  )
}

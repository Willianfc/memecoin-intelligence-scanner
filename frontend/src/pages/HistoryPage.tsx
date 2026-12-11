/** Histórico de Operações — trades fechados do paper trading. */

import { useQuery } from '@tanstack/react-query'

import { Badge, EmptyState, Loading } from '@/components/ui'
import { fmtDateTime, fmtPct, fmtPrice, fmtUSD, pnlColor } from '@/lib/format'
import { api } from '@/services/api'

export default function HistoryPage() {
  const { data: trades, isLoading } = useQuery({
    queryKey: ['paper-trades'],
    queryFn: () => api.paperTrades(),
    refetchInterval: 30_000,
  })
  const { data: strategies } = useQuery({ queryKey: ['strategies'], queryFn: api.strategies })

  const stratName = (id: number) => strategies?.find((s) => s.id === id)?.name ?? `BOT ${id}`

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Histórico de Operações</h1>
        <p className="text-sm text-muted">Trades virtuais encerrados — com taxas, slippage e motivo de saída.</p>
      </div>

      {trades?.length ? (
        <div className="overflow-x-auto rounded-lg border border-border">
          <table className="w-full text-left text-xs">
            <thead className="bg-surface2 text-muted">
              <tr>
                <th className="px-3 py-2">Token</th>
                <th>Chain</th>
                <th>Estratégia</th>
                <th>Entrada</th>
                <th>Saída</th>
                <th>Investido</th>
                <th>Retornado</th>
                <th>PnL</th>
                <th>%</th>
                <th>Taxas</th>
                <th>Motivo</th>
                <th>Duração</th>
                <th>Fechado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {trades.map((t) => (
                <tr key={t.id} className="bg-surface hover:bg-surface2">
                  <td className="px-3 py-2 font-medium">{t.token_symbol ?? '—'}</td>
                  <td><Badge>{t.chain_id}</Badge></td>
                  <td className="text-muted">{stratName(t.strategy_id)}</td>
                  <td className="font-mono">{fmtPrice(t.entry_price_usd)}</td>
                  <td className="font-mono">{fmtPrice(t.exit_price_usd)}</td>
                  <td className="font-mono">{fmtUSD(t.invested_usd)}</td>
                  <td className="font-mono">{fmtUSD(t.returned_usd)}</td>
                  <td className={`font-mono ${pnlColor(t.pnl_usd)}`}>{fmtUSD(t.pnl_usd)}</td>
                  <td className={`font-mono ${pnlColor(t.pnl_pct)}`}>{fmtPct(t.pnl_pct)}</td>
                  <td className="font-mono text-muted">{fmtUSD(t.total_fees_usd)}</td>
                  <td><Badge variant="warn">{t.close_reason}</Badge></td>
                  <td className="text-muted">{t.hold_minutes ? `${t.hold_minutes.toFixed(0)}m` : '—'}</td>
                  <td className="text-muted">{fmtDateTime(t.closed_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyState message="Nenhuma operação encerrada ainda." />
      )}
    </div>
  )
}

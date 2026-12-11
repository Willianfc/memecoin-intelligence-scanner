/** Ranking de Estratégias — desempenho líquido comparado. */

import { useQuery } from '@tanstack/react-query'
import { Trophy } from 'lucide-react'

import { Badge, Card, EmptyState, Loading } from '@/components/ui'
import { fmtPct, fmtUSD, pnlColor } from '@/lib/format'
import { api } from '@/services/api'

export default function RankingPage() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ['paper-summary'],
    queryFn: api.paperSummary,
    refetchInterval: 30_000,
  })
  const { data: strategies } = useQuery({ queryKey: ['strategies'], queryFn: api.strategies })

  const stratInfo = (id: number) => strategies?.find((s) => s.id === id)

  const ranked = [...(summary ?? [])].sort(
    (a, b) => (b.realized_pnl_usd ?? 0) - (a.realized_pnl_usd ?? 0),
  )

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Ranking de Estratégias</h1>
        <p className="text-sm text-muted">
          Desempenho financeiro líquido real (simulado com dados reais) por estratégia.
        </p>
      </div>

      {ranked.length ? (
        <Card>
          <table className="w-full text-left text-sm">
            <thead className="text-muted">
              <tr>
                <th className="py-2">#</th>
                <th>Estratégia</th>
                <th>Trades</th>
                <th>Win rate</th>
                <th>PnL médio</th>
                <th>PnL total</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {ranked.map((r, i) => {
                const s = stratInfo(r.strategy_id)
                return (
                  <tr key={r.strategy_id} className="hover:bg-surface2">
                    <td className="py-2">
                      <div className="flex items-center gap-1">
                        {i === 0 && <Trophy className="h-4 w-4 text-warn" />}
                        {i + 1}
                      </div>
                    </td>
                    <td>
                      <div className="font-medium">{s?.name ?? `BOT ${r.strategy_id}`}</div>
                      <div className="text-xs text-muted">{s?.description}</div>
                    </td>
                    <td>{r.total_trades}</td>
                    <td>{r.win_rate !== null ? fmtPct((r.win_rate ?? 0) * 100, 0) : '—'}</td>
                    <td className={`font-mono ${pnlColor(r.avg_pnl_pct)}`}>{fmtPct(r.avg_pnl_pct)}</td>
                    <td className={`font-mono font-semibold ${pnlColor(r.realized_pnl_usd)}`}>
                      {fmtUSD(r.realized_pnl_usd)}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </Card>
      ) : (
        <EmptyState message="Sem trades fechados ainda — o ranking aparece quando as estratégias começarem a operar." />
      )}

      <Card className="border-warn/30">
        <p className="text-xs text-muted">
          Nota: resultados de paper trading com dados reais. Não representam garantia
          de lucro em operações reais — slippage real, gas e execução on-chain podem
          diferir significativamente.
        </p>
      </Card>
    </div>
  )
}

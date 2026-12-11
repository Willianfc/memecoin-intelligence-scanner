/** Smart Money — tokens com atividade de carteiras qualificadas. */

import { useQuery } from '@tanstack/react-query'

import OpportunityTable from '@/components/OpportunityTable'
import { Card, EmptyState, Loading, StatCard } from '@/components/ui'
import { fmtUSD, pnlColor } from '@/lib/format'
import { api } from '@/services/api'

export default function SmartMoneyPage() {
  const { data: opps, isLoading } = useQuery({
    queryKey: ['smart-opps'],
    queryFn: () => api.opportunities({ limit: 300 }),
    refetchInterval: 30_000,
  })
  const { data: wallets } = useQuery({
    queryKey: ['smart-wallets'],
    queryFn: () => api.wallets(true),
    refetchInterval: 60_000,
  })

  const smartTokens = (opps ?? []).filter((t) => t.smart_money_count > 0)
  const topWallets = (wallets ?? []).slice(0, 10)

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Smart Money</h1>
        <p className="text-sm text-muted">
          Tokens comprados por carteiras historicamente lucrativas (qualificação por desempenho real).
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard title="Carteiras qualificadas" value={wallets?.length ?? 0} />
        <StatCard title="Tokens com smart money" value={smartTokens.length} />
      </div>

      <Card>
        <h2 className="mb-3 font-semibold">Top carteiras por desempenho verificado</h2>
        {topWallets.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-muted">
                <tr>
                  <th className="py-1">Carteira</th>
                  <th>Chain</th>
                  <th>Trades</th>
                  <th>Win rate</th>
                  <th>Profit Factor</th>
                  <th>PnL realizado</th>
                  <th>Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {topWallets.map((w) => (
                  <tr key={w.id}>
                    <td className="py-1 font-mono">{w.address.slice(0, 10)}…</td>
                    <td>{w.chain_id}</td>
                    <td>{w.closed_trades ?? '—'}</td>
                    <td>{w.win_rate !== null ? `${((w.win_rate ?? 0) * 100).toFixed(0)}%` : '—'}</td>
                    <td className="font-mono">{w.profit_factor?.toFixed(2) ?? '—'}</td>
                    <td className={`font-mono ${pnlColor(w.realized_pnl_usd)}`}>{fmtUSD(w.realized_pnl_usd)}</td>
                    <td className="font-mono text-primary">{w.smart_score ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="Nenhuma carteira qualificada ainda — o sistema precisa de histórico de trades on-chain." />
        )}
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold">Tokens com atividade smart money</h2>
        {smartTokens.length ? (
          <OpportunityTable rows={smartTokens} />
        ) : (
          <EmptyState message="Nenhum token com smart money detectado ainda — coletores de trades precisam acumular dados." />
        )}
      </Card>
    </div>
  )
}

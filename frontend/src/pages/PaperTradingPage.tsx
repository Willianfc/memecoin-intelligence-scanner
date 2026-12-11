/** Paper Trading — contas virtuais por estratégia. */

import { useQuery } from '@tanstack/react-query'

import { Badge, Card, EmptyState, Loading, StatCard } from '@/components/ui'
import { fmtUSD, pnlColor } from '@/lib/format'
import { api } from '@/services/api'

export default function PaperTradingPage() {
  const { data: accounts, isLoading } = useQuery({
    queryKey: ['paper-accounts'],
    queryFn: api.paperAccounts,
    refetchInterval: 15_000,
  })
  const { data: summary } = useQuery({
    queryKey: ['paper-summary'],
    queryFn: api.paperSummary,
    refetchInterval: 30_000,
  })

  if (isLoading) return <Loading />

  const totalBalance = (accounts ?? []).reduce(
    (s, a) => s + a.balance_usd + a.open_positions_value_usd, 0,
  )
  const totalPnl = (accounts ?? []).reduce((s, a) => s + a.realized_pnl_usd, 0)
  const totalTrades = (accounts ?? []).reduce((s, a) => s + a.total_trades, 0)

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Paper Trading</h1>
        <p className="text-sm text-muted">
          Simulação com dados reais de mercado — saldo virtual, sem fundos reais.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard title="Patrimônio total" value={fmtUSD(totalBalance)} />
        <StatCard
          title="PnL realizado"
          value={<span className={pnlColor(totalPnl)}>{fmtUSD(totalPnl)}</span>}
        />
        <StatCard title="Trades fechados" value={totalTrades} />
        <StatCard
          title="Posições abertas"
          value={(accounts ?? []).reduce((s, a) => s + a.open_positions, 0)}
        />
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {(accounts ?? []).map((acc) => {
          const pnl = acc.realized_pnl_usd
          const equity = acc.balance_usd + acc.open_positions_value_usd
          const roi = ((equity / acc.starting_balance_usd) - 1) * 100
          return (
            <Card key={acc.id}>
              <div className="mb-2 flex items-center justify-between">
                <h2 className="text-sm font-semibold">{acc.name}</h2>
                <Badge variant={pnl >= 0 ? 'up' : 'down'}>{roi >= 0 ? '+' : ''}{roi.toFixed(1)}%</Badge>
              </div>
              <dl className="space-y-1 text-sm">
                <div className="flex justify-between">
                  <dt className="text-muted">Saldo disponível</dt>
                  <dd className="font-mono">{fmtUSD(acc.balance_usd)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-muted">Em posições</dt>
                  <dd className="font-mono">{fmtUSD(acc.open_positions_value_usd)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-muted">PnL realizado</dt>
                  <dd className={`font-mono ${pnlColor(pnl)}`}>{fmtUSD(pnl)}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-muted">Posições abertas</dt>
                  <dd>{acc.open_positions}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-muted">Trades</dt>
                  <dd>{acc.total_trades}</dd>
                </div>
              </dl>
            </Card>
          )
        })}
        {!accounts?.length && (
          <EmptyState message="Nenhuma conta virtual — as contas são criadas quando as estratégias iniciam." />
        )}
      </div>
    </div>
  )
}

/** Carteiras Monitoradas / Monitor de Whales. */

import { useQuery } from '@tanstack/react-query'

import { Badge, Card, EmptyState, Loading, StatCard } from '@/components/ui'
import { fmtPct, fmtUSD, pnlColor } from '@/lib/format'
import { api } from '@/services/api'

export default function WalletsPage({ mode }: { mode: 'all' | 'whales' }) {
  const { data: wallets, isLoading } = useQuery({
    queryKey: ['wallets', mode],
    queryFn: () => api.wallets(false),
    refetchInterval: 60_000,
  })

  const rows = (wallets ?? []).filter((w) =>
    mode === 'whales' ? (w.realized_pnl_usd ?? 0) > 1000 || (w.sample_size ?? 0) > 10 : true,
  )

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">
          {mode === 'whales' ? 'Monitor de Whales' : 'Carteiras Monitoradas'}
        </h1>
        <p className="text-sm text-muted">
          {mode === 'whales'
            ? 'Carteiras com volume/lucro elevado observadas nas transações coletadas.'
            : 'Todas as carteiras observadas em transações de tokens monitorados.'}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard title="Carteiras rastreadas" value={rows.length} />
        <StatCard
          title="Smart money"
          value={rows.filter((w) => w.is_smart_money).length}
        />
      </div>

      <Card>
        {rows.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-muted">
                <tr>
                  <th className="py-1">Carteira</th>
                  <th>Chain</th>
                  <th>Tipo</th>
                  <th>Amostras</th>
                  <th>Trades fechados</th>
                  <th>Win rate</th>
                  <th>Profit Factor</th>
                  <th>ROI</th>
                  <th>PnL realizado</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {rows.map((w) => (
                  <tr key={w.id} className="hover:bg-surface2">
                    <td className="py-1 font-mono">{w.address.slice(0, 14)}…</td>
                    <td><Badge>{w.chain_id}</Badge></td>
                    <td>
                      {w.is_smart_money ? (
                        <Badge variant="primary">smart</Badge>
                      ) : (
                        <Badge>comum</Badge>
                      )}
                    </td>
                    <td>{w.sample_size}</td>
                    <td>{w.closed_trades ?? '—'}</td>
                    <td>{w.win_rate !== null ? fmtPct((w.win_rate ?? 0) * 100, 0) : '—'}</td>
                    <td className="font-mono">{w.profit_factor?.toFixed(2) ?? '—'}</td>
                    <td className={`font-mono ${pnlColor(w.roi_pct)}`}>{fmtPct(w.roi_pct)}</td>
                    <td className={`font-mono ${pnlColor(w.realized_pnl_usd)}`}>
                      {fmtUSD(w.realized_pnl_usd)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <EmptyState message="Nenhuma carteira registrada — o coletor de trades precisa observar transações com endereços de makers." />
        )}
      </Card>
    </div>
  )
}

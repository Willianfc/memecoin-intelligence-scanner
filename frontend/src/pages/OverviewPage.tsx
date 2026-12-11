/** Visão Geral — estatísticas do dashboard (seção 17). */

import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { Badge, Card, Loading, SecurityBadge, StatCard } from '@/components/ui'
import { fmtDateTime, fmtUSD, pnlColor, scoreColor } from '@/lib/format'
import { api } from '@/services/api'

export default function OverviewPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['overview'],
    queryFn: api.overview,
    refetchInterval: 15_000,
  })
  const { data: topOpps } = useQuery({
    queryKey: ['top-opps'],
    queryFn: () => api.opportunities({ limit: 5 }),
    refetchInterval: 30_000,
  })

  if (isLoading || !data) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Visão Geral</h1>
        <span className="text-xs text-muted">
          Última atualização: {fmtDateTime(data.last_update)}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-6">
        <StatCard title="Tokens monitorados" value={data.total_tokens} />
        <StatCard title="Chains ativas" value={data.active_chains} />
        <StatCard title="Novos (1h)" value={data.new_tokens_1h} subtitle={`${data.new_tokens_24h} em 24h`} />
        <StatCard
          title="Oportunidades"
          value={<span className="text-up">{data.opportunities}</span>}
          subtitle="score ≥ 75"
        />
        <StatCard
          title="Reprovados"
          value={<span className="text-down">{data.rejected_tokens}</span>}
          subtitle={`${data.insufficient_data} sem dados`}
        />
        <StatCard title="Smart Money" value={data.tokens_with_smart_money} subtitle="tokens com carteiras smart" />
        <StatCard title="Posições abertas" value={data.open_positions} subtitle="paper trading" />
        <StatCard
          title="PnL virtual"
          value={<span className={pnlColor(data.virtual_pnl_usd)}>{fmtUSD(data.virtual_pnl_usd)}</span>}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-semibold">Top Oportunidades</h2>
            <Link to="/scanner" className="text-xs text-primary hover:underline">
              Ver scanner →
            </Link>
          </div>
          {topOpps && topOpps.length > 0 ? (
            <div className="space-y-2">
              {topOpps.map((t) => (
                <Link
                  key={t.id}
                  to={`/token/${t.id}`}
                  className="flex items-center justify-between rounded border border-border bg-surface2 px-3 py-2 hover:border-primary/50"
                >
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm">{t.symbol ?? t.address.slice(0, 8)}</span>
                    <Badge>{t.chain_id}</Badge>
                    <SecurityBadge status={t.security_status} />
                  </div>
                  <div className="flex items-center gap-3 text-sm">
                    <span className="text-muted">{fmtUSD(t.last_market_cap)}</span>
                    <span className={`font-mono font-semibold ${scoreColor(t.last_opportunity_score)}`}>
                      {t.last_opportunity_score?.toFixed(0)}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted">
              Nenhuma oportunidade com score registrado ainda — o motor de scoring
              precisa de alguns ciclos de coleta.
            </p>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 font-semibold">Status dos Workers</h2>
          <div className="space-y-1.5">
            {data.workers.map((w) => (
              <div key={w.name} className="flex items-center justify-between text-sm">
                <div className="flex items-center gap-2">
                  <span
                    className={`h-2 w-2 rounded-full ${
                      w.last_error ? 'bg-down' : w.running ? 'bg-up' : 'bg-muted'
                    }`}
                  />
                  <span className="font-mono text-xs">{w.name}</span>
                </div>
                <div className="text-xs text-muted">
                  {w.last_error ? (
                    <span className="text-down">{w.last_error.slice(0, 40)}</span>
                  ) : (
                    `${w.run_count} ciclos`
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}

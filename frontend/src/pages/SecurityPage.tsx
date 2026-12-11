/** Análise de Segurança — distribuição e tokens por status. */

import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'

import { Badge, Card, EmptyState, Loading, SecurityBadge, StatCard } from '@/components/ui'
import { fmtUSD, shortAddr } from '@/lib/format'
import { api } from '@/services/api'

const STATUS_LABEL: Record<string, string> = {
  approved: 'Aprovados',
  attention: 'Atenção',
  high_risk: 'Alto risco',
  rejected: 'Reprovados',
  insufficient_data: 'Dados insuficientes',
  pending: 'Pendentes',
}

export default function SecurityPage() {
  const { data: overview, isLoading } = useQuery({
    queryKey: ['security-overview'],
    queryFn: api.securityOverview,
    refetchInterval: 60_000,
  })
  const { data: flagged } = useQuery({
    queryKey: ['security-flagged'],
    queryFn: () => api.tokens({ security_status: 'rejected', limit: 50 }),
    refetchInterval: 60_000,
  })
  const { data: attention } = useQuery({
    queryKey: ['security-attention'],
    queryFn: () => api.tokens({ security_status: 'high_risk', limit: 50 }),
    refetchInterval: 60_000,
  })

  if (isLoading) return <Loading />
  const total = Object.values(overview ?? {}).reduce((s, v) => s + v, 0)

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Análise de Segurança</h1>
        <p className="text-sm text-muted">
          Verificações via GoPlus (EVM) e RugCheck (Solana). Aprovação não é garantia de segurança.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
        {Object.entries(STATUS_LABEL).map(([key, label]) => (
          <StatCard
            key={key}
            title={label}
            value={overview?.[key] ?? 0}
            subtitle={total ? `${(((overview?.[key] ?? 0) / total) * 100).toFixed(0)}%` : ''}
          />
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 font-semibold text-down">Reprovados</h2>
          {flagged?.length ? (
            <div className="space-y-1.5">
              {flagged.map((t) => (
                <Link
                  key={t.id}
                  to={`/token/${t.id}`}
                  className="flex items-center justify-between rounded border border-down/30 bg-down/5 px-3 py-1.5 text-sm hover:border-down/60"
                >
                  <span className="font-mono">{t.symbol ?? shortAddr(t.address)}</span>
                  <div className="flex items-center gap-2">
                    <Badge>{t.chain_id}</Badge>
                    <span className="text-xs text-muted">{fmtUSD(t.last_liquidity_usd)}</span>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <EmptyState message="Nenhum token reprovado até o momento." />
          )}
        </Card>

        <Card>
          <h2 className="mb-3 font-semibold text-warn">Alto risco</h2>
          {attention?.length ? (
            <div className="space-y-1.5">
              {attention.map((t) => (
                <Link
                  key={t.id}
                  to={`/token/${t.id}`}
                  className="flex items-center justify-between rounded border border-warn/30 bg-warn/5 px-3 py-1.5 text-sm hover:border-warn/60"
                >
                  <span className="font-mono">{t.symbol ?? shortAddr(t.address)}</span>
                  <div className="flex items-center gap-2">
                    <Badge>{t.chain_id}</Badge>
                    <SecurityBadge status={t.security_status} />
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <EmptyState message="Nenhum token de alto risco até o momento." />
          )}
        </Card>
      </div>
    </div>
  )
}

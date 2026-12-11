/** Alertas — feed de eventos do sistema com severidade. */

import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { useState } from 'react'

import { Badge, Card, EmptyState, Loading } from '@/components/ui'
import { fmtDateTime } from '@/lib/format'
import { api } from '@/services/api'

const SEVERITY_VARIANT: Record<string, 'down' | 'warn' | 'primary' | 'default'> = {
  critical: 'down',
  high: 'warn',
  info: 'primary',
  low: 'default',
}

const TYPE_LABEL: Record<string, string> = {
  new_token: 'Novo token',
  opportunity_high: 'Oportunidade alta',
  volume_acceleration: 'Aceleração de volume',
  smart_money_entry: 'Smart money',
  security_risk: 'Risco de segurança',
  api_failure: 'Falha de API',
  paper_buy: 'Compra virtual',
  paper_sell: 'Venda virtual',
}

export default function AlertsPage() {
  const [severityFilter, setSeverityFilter] = useState('')
  const { data: alerts, isLoading } = useQuery({
    queryKey: ['alerts', severityFilter],
    queryFn: () => api.alerts({ severity: severityFilter || undefined, limit: 200 }),
    refetchInterval: 15_000,
  })

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Alertas</h1>
          <p className="text-sm text-muted">Eventos relevantes com deduplicação e cooldown.</p>
        </div>
        <select
          className="rounded border border-border bg-surface2 px-2 py-1.5 text-sm"
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
        >
          <option value="">Todas severidades</option>
          <option value="critical">Crítico</option>
          <option value="high">Alto</option>
          <option value="info">Info</option>
        </select>
      </div>

      {alerts?.length ? (
        <div className="space-y-2">
          {alerts.map((a) => (
            <Card key={a.id} className="p-3">
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <Badge variant={SEVERITY_VARIANT[a.severity] ?? 'default'}>
                      {a.severity}
                    </Badge>
                    <Badge>{TYPE_LABEL[a.alert_type] ?? a.alert_type}</Badge>
                    <span className="text-xs text-muted">{fmtDateTime(a.created_at)}</span>
                  </div>
                  <div className="mt-1 text-sm font-medium">{a.title}</div>
                  <div className="mt-0.5 text-xs text-muted">{a.message}</div>
                </div>
                {a.token_id && (
                  <Link
                    to={`/token/${a.token_id}`}
                    className="shrink-0 text-xs text-primary hover:underline"
                  >
                    ver token →
                  </Link>
                )}
              </div>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState message="Nenhum alerta registrado ainda." />
      )}
    </div>
  )
}

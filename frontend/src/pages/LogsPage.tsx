/** Logs do Sistema — eventos gravados em system_logs. */

import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Badge, Card, EmptyState } from '@/components/ui'
import { fmtDateTime } from '@/lib/format'
import { api } from '@/services/api'

const LEVEL_VARIANT: Record<string, 'down' | 'warn' | 'primary' | 'default'> = {
  error: 'down',
  critical: 'down',
  warning: 'warn',
  info: 'primary',
  debug: 'default',
}

export default function LogsPage() {
  const [token] = useState(() => localStorage.getItem('admin_token') ?? '')
  const { data: logs, error } = useQuery({
    queryKey: ['admin-logs', token],
    queryFn: () => api.adminLogs(token),
    enabled: !!token,
    refetchInterval: 15_000,
    retry: false,
  })

  const authError = (error as Error)?.message?.includes('401')

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Logs do Sistema</h1>
        <p className="text-sm text-muted">Eventos estruturados gravados no banco.</p>
      </div>

      {!token && (
        <Card className="border-warn/30">
          <p className="text-sm text-muted">
            Configure o token administrativo em <strong>Configurações</strong> para ver os logs.
          </p>
        </Card>
      )}
      {authError && (
        <Card className="border-down/30">
          <p className="text-sm text-down">Token inválido.</p>
        </Card>
      )}

      {logs && (
        <Card>
          {logs.length ? (
            <div className="max-h-[70vh] space-y-1 overflow-y-auto font-mono text-xs">
              {logs.map((l, i) => (
                <div key={i} className="flex items-start gap-2 border-b border-border/50 py-1">
                  <Badge variant={LEVEL_VARIANT[l.level] ?? 'default'}>{l.level}</Badge>
                  <span className="w-24 shrink-0 text-muted">{l.component}</span>
                  <span className="flex-1 text-slate-300">{l.message}</span>
                  <span className="shrink-0 text-muted">{fmtDateTime(l.created_at)}</span>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState message="Nenhum log gravado ainda." />
          )}
        </Card>
      )}
    </div>
  )
}

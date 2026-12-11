/** APIs e Integrações — status real de cada provedor. */

import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Badge, Card, EmptyState } from '@/components/ui'
import { api } from '@/services/api'

export default function IntegrationsPage() {
  const [token] = useState(() => localStorage.getItem('admin_token') ?? '')

  const { data: integrations, error } = useQuery({
    queryKey: ['admin-integrations', token],
    queryFn: () => api.adminIntegrations(token),
    enabled: !!token,
    retry: false,
  })
  const { data: usage } = useQuery({
    queryKey: ['admin-usage', token],
    queryFn: () => api.adminApiUsage(token),
    enabled: !!token,
    retry: false,
  })

  const authError = (error as Error)?.message?.includes('401')

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">APIs e Integrações</h1>
        <p className="text-sm text-muted">Status real dos provedores de dados externos.</p>
      </div>

      {!token && (
        <Card className="border-warn/30">
          <p className="text-sm text-muted">
            Configure o token administrativo em <strong>Configurações</strong> para ver o status das integrações.
          </p>
        </Card>
      )}

      {authError && (
        <Card className="border-down/30">
          <p className="text-sm text-down">Token administrativo inválido.</p>
        </Card>
      )}

      {integrations && (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {Object.entries(integrations).map(([name, info]) => {
            const cfg = info as Record<string, unknown>
            const enabled = cfg.enabled === true
            const breaker = cfg.breaker as { state?: string; consecutive_failures?: number } | undefined
            const usageData = usage?.[name]
            return (
              <Card key={name}>
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold capitalize">{name}</h2>
                  <Badge variant={enabled ? 'up' : 'default'}>
                    {enabled ? 'Ativo' : 'Inativo'}
                  </Badge>
                </div>
                <dl className="mt-2 space-y-1 text-xs">
                  <div className="flex justify-between">
                    <dt className="text-muted">Requer chave</dt>
                    <dd>{cfg.requires_key === true ? 'Sim' : 'Não'}</dd>
                  </div>
                  {cfg.requires_key === true && (
                    <div className="flex justify-between">
                      <dt className="text-muted">Credencial</dt>
                      <dd>
                        {cfg.configured === true ? (
                          <Badge variant="up">configurada</Badge>
                        ) : (
                          <Badge variant="warn">ausente</Badge>
                        )}
                      </dd>
                    </div>
                  )}
                  {breaker && (
                    <div className="flex justify-between">
                      <dt className="text-muted">Circuit breaker</dt>
                      <dd>
                        <Badge variant={breaker.state === 'closed' ? 'up' : 'down'}>
                          {String(breaker.state ?? 'unknown')}
                        </Badge>
                      </dd>
                    </div>
                  )}
                  {usageData && (
                    <div className="flex justify-between">
                      <dt className="text-muted">Requisições (1h)</dt>
                      <dd className="font-mono">
                        <span className="text-up">{usageData.ok}</span>
                        {' / '}
                        <span className={usageData.fail ? 'text-down' : ''}>{usageData.fail}</span>
                      </dd>
                    </div>
                  )}
                </dl>
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}

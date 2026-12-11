/** Configurações — chains, intervalos e parâmetros (requer ADMIN_TOKEN). */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { Badge, Card, EmptyState } from '@/components/ui'
import { api } from '@/services/api'

export default function ConfigPage() {
  const qc = useQueryClient()
  const [token, setToken] = useState(() => localStorage.getItem('admin_token') ?? '')
  const [authorized, setAuthorized] = useState(!!token)

  const { data: chains, error } = useQuery({
    queryKey: ['admin-chains', token],
    queryFn: () => api.adminChains(token),
    enabled: authorized,
    retry: false,
  })
  const { data: settings } = useQuery({
    queryKey: ['admin-settings', token],
    queryFn: () => api.adminSettings(token),
    enabled: authorized,
    retry: false,
  })

  const toggleChain = useMutation({
    mutationFn: ({ id, enabled }: { id: string; enabled: boolean }) =>
      api.updateChain(token, id, { enabled }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-chains'] }),
  })

  const authError = (error as Error)?.message?.includes('401')

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Configurações</h1>
        <p className="text-sm text-muted">Requer o token administrativo configurado em .env (ADMIN_TOKEN).</p>
      </div>

      <Card>
        <div className="flex gap-2">
          <input
            type="password"
            className="flex-1 rounded border border-border bg-surface2 px-3 py-2 text-sm outline-none focus:border-primary"
            placeholder="Token administrativo"
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />
          <button
            onClick={() => {
              localStorage.setItem('admin_token', token)
              setAuthorized(true)
            }}
            className="rounded bg-primary px-4 py-2 text-sm font-medium text-background hover:opacity-90"
          >
            Autenticar
          </button>
        </div>
        {authError && (
          <p className="mt-2 text-xs text-down">Token inválido — verifique ADMIN_TOKEN no backend.</p>
        )}
      </Card>

      {authorized && !authError && (
        <>
          <Card>
            <h2 className="mb-3 font-semibold">Chains monitoradas</h2>
            {chains?.length ? (
              <div className="grid gap-2 md:grid-cols-2">
                {chains.map((c) => (
                  <div key={c.chain_id} className="flex items-center justify-between rounded border border-border bg-surface2 px-3 py-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium">{c.name}</span>
                      <Badge>{c.chain_type}</Badge>
                      {!c.verified && <Badge variant="warn">não verificada</Badge>}
                    </div>
                    <button
                      onClick={() => toggleChain.mutate({ id: c.chain_id, enabled: !c.enabled })}
                      className={`rounded border px-2 py-0.5 text-xs ${
                        c.enabled ? 'border-up/40 text-up' : 'border-border text-muted'
                      }`}
                    >
                      {c.enabled ? 'Ativa' : 'Inativa'}
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState message="Nenhuma chain configurada." />
            )}
          </Card>

          <Card>
            <h2 className="mb-3 font-semibold">Parâmetros de coleta e paper trading</h2>
            {settings ? (
              <pre className="overflow-x-auto rounded bg-surface2 p-3 text-xs text-slate-300">
                {JSON.stringify(settings, null, 2)}
              </pre>
            ) : (
              <EmptyState message="Configurações indisponíveis." />
            )}
          </Card>
        </>
      )}
    </div>
  )
}

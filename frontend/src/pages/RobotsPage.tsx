/** Robôs — as 5 estratégias com status e configuração. */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { Badge, Card, EmptyState, Loading } from '@/components/ui'
import { fmtUSD, pnlColor } from '@/lib/format'
import { api } from '@/services/api'

export default function RobotsPage() {
  const qc = useQueryClient()
  const { data: strategies, isLoading } = useQuery({
    queryKey: ['strategies'],
    queryFn: api.strategies,
    refetchInterval: 20_000,
  })
  const [expanded, setExpanded] = useState<number | null>(null)

  const toggle = useMutation({
    mutationFn: ({ id, enabled }: { id: number; enabled: boolean }) =>
      api.updateStrategy(id, { enabled }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['strategies'] }),
  })

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Robôs de Trading</h1>
        <p className="text-sm text-muted">
          Cinco estratégias independentes — parâmetros experimentais configuráveis.
        </p>
      </div>

      <div className="space-y-3">
        {(strategies ?? []).map((s) => (
          <Card key={s.id}>
            <div className="flex flex-wrap items-center gap-3">
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h2 className="font-semibold">{s.name}</h2>
                  <Badge variant={s.enabled ? 'up' : 'default'}>
                    {s.enabled ? 'Ativo' : 'Inativo'}
                  </Badge>
                </div>
                <p className="mt-0.5 text-xs text-muted">{s.description}</p>
              </div>
              <div className="flex items-center gap-4 text-sm">
                <div className="text-center">
                  <div className="font-mono">{s.open_positions}</div>
                  <div className="text-[10px] text-muted">posições</div>
                </div>
                <div className="text-center">
                  <div className="font-mono">{s.total_signals}</div>
                  <div className="text-[10px] text-muted">sinais</div>
                </div>
                <div className="text-center">
                  <div className="font-mono">{s.total_trades}</div>
                  <div className="text-[10px] text-muted">trades</div>
                </div>
                <div className="text-center">
                  <div className={`font-mono ${pnlColor(s.realized_pnl_usd)}`}>
                    {fmtUSD(s.realized_pnl_usd)}
                  </div>
                  <div className="text-[10px] text-muted">PnL</div>
                </div>
                <button
                  onClick={() => toggle.mutate({ id: s.id, enabled: !s.enabled })}
                  className={`rounded border px-3 py-1 text-xs ${
                    s.enabled
                      ? 'border-down/40 text-down hover:bg-down/10'
                      : 'border-up/40 text-up hover:bg-up/10'
                  }`}
                >
                  {s.enabled ? 'Desativar' : 'Ativar'}
                </button>
                <button
                  onClick={() => setExpanded(expanded === s.id ? null : s.id)}
                  className="rounded border border-border px-3 py-1 text-xs text-muted hover:text-slate-200"
                >
                  {expanded === s.id ? 'Ocultar' : 'Parâmetros'}
                </button>
              </div>
            </div>
            {expanded === s.id && s.params && (
              <div className="mt-3 rounded border border-border bg-surface2 p-3">
                <div className="grid grid-cols-2 gap-1 text-xs md:grid-cols-3">
                  {Object.entries(s.params).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-2 py-0.5">
                      <span className="text-muted">{k}</span>
                      <span className="font-mono">{String(v)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        ))}
        {!strategies?.length && (
          <EmptyState message="Estratégias ainda não registradas — aguarde a inicialização." />
        )}
      </div>
    </div>
  )
}

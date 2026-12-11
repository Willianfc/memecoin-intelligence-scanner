/** Backtesting — execuções e status honesto (dados insuficientes visíveis). */

import { useQuery } from '@tanstack/react-query'

import { Badge, Card, EmptyState, Loading } from '@/components/ui'
import { fmtDateTime } from '@/lib/format'
import { api } from '@/services/api'

const STATUS_VARIANT: Record<string, 'up' | 'warn' | 'down' | 'default'> = {
  completed: 'up',
  running: 'warn',
  failed: 'down',
  insufficient_data: 'warn',
  pending: 'default',
}

export default function BacktestingPage() {
  const { data: runs, isLoading } = useQuery({
    queryKey: ['backtests'],
    queryFn: api.backtests,
    refetchInterval: 30_000,
  })
  const { data: strategies } = useQuery({ queryKey: ['strategies'], queryFn: api.strategies })

  const stratName = (id: number) => strategies?.find((s) => s.id === id)?.name ?? `BOT ${id}`

  if (isLoading) return <Loading />

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Backtesting</h1>
        <p className="text-sm text-muted">
          Simulações sobre dados históricos reais coletados — validação cega e custos reais de execução.
        </p>
      </div>

      <Card className="border-warn/30">
        <h2 className="mb-1 text-sm font-semibold text-warn">Status do módulo</h2>
        <p className="text-sm text-muted">
          O motor de backtesting requer histórico acumulado de snapshots e trades.
          Com {runs?.length ?? 0} execuções registradas, resultados confiáveis exigem
          dias de coleta contínua. Backtests indicados como insuficientes não são
          apresentados como válidos.
        </p>
      </Card>

      {runs?.length ? (
        <Card>
          <table className="w-full text-left text-xs">
            <thead className="text-muted">
              <tr>
                <th className="py-1">ID</th>
                <th>Estratégia</th>
                <th>Status</th>
                <th>Criado</th>
                <th>Mensagem</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {runs.map((r) => (
                <tr key={r.id}>
                  <td className="py-1 font-mono">{r.id}</td>
                  <td>{stratName(r.strategy_id)}</td>
                  <td>
                    <Badge variant={STATUS_VARIANT[r.status] ?? 'default'}>{r.status}</Badge>
                  </td>
                  <td className="text-muted">{fmtDateTime(r.created_at)}</td>
                  <td className="text-muted">{r.status_message ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      ) : (
        <EmptyState message="Nenhum backtest executado ainda — o histórico precisa acumular." />
      )}
    </div>
  )
}

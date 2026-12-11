/** Machine Learning — status honesto do pipeline (sem previsões até dados suficientes). */

import { useQuery } from '@tanstack/react-query'
import { Brain } from 'lucide-react'

import { Badge, Card, Loading, StatCard } from '@/components/ui'
import { api } from '@/services/api'

export default function MLPage() {
  const { data: ml, isLoading } = useQuery({
    queryKey: ['ml-status'],
    queryFn: api.mlStatus,
    refetchInterval: 60_000,
  })

  if (isLoading || !ml) return <Loading />

  const progress = Math.min(100, (ml.snapshots_collected / ml.minimum_samples_required) * 100)

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">Machine Learning</h1>
        <p className="text-sm text-muted">
          Pipeline de features e modelos — treinamento condicionado a dados suficientes.
        </p>
      </div>

      <Card className={ml.enabled ? 'border-up/30' : 'border-warn/30'}>
        <div className="flex items-center gap-3">
          <Brain className={`h-8 w-8 ${ml.enabled ? 'text-up' : 'text-warn'}`} />
          <div>
            <div className="font-semibold">
              {ml.enabled ? 'Ativo' : 'Desativado'}
            </div>
            <div className="text-sm text-muted">{ml.reason}</div>
          </div>
        </div>
      </Card>

      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard title="Snapshots coletados" value={ml.snapshots_collected.toLocaleString()} />
        <StatCard title="Linhas de features" value={ml.feature_rows} />
        <StatCard title="Previsões emitidas" value={ml.predictions} />
        <StatCard title="Mínimo requerido" value={ml.minimum_samples_required.toLocaleString()} />
      </div>

      <Card>
        <h2 className="mb-2 text-sm font-semibold">Progresso de dados para treino</h2>
        <div className="h-3 w-full overflow-hidden rounded-full bg-surface2">
          <div
            className="h-full bg-primary transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="mt-1 text-xs text-muted">
          {progress.toFixed(1)}% do mínimo necessário — o modelo só treina com dados suficientes.
        </p>
      </Card>

      <Card>
        <h2 className="mb-2 text-sm font-semibold">Modelos registrados</h2>
        {ml.models.length ? (
          <table className="w-full text-left text-xs">
            <thead className="text-muted">
              <tr><th className="py-1">Nome</th><th>Versão</th><th>Alvo</th><th>Amostras</th><th>Ativo</th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {ml.models.map((m, i) => (
                <tr key={i}>
                  <td className="py-1">{m.name}</td>
                  <td className="font-mono">{m.version}</td>
                  <td>{m.target}</td>
                  <td>{m.trained_on_samples}</td>
                  <td>{m.is_active ? <Badge variant="up">sim</Badge> : <Badge>não</Badge>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-sm text-muted">Nenhum modelo treinado ainda.</p>
        )}
      </Card>
    </div>
  )
}

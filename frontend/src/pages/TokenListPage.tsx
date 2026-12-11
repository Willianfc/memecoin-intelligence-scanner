/** Página de listagem de tokens — modos por rota (menu seção 18). */

import { useQuery } from '@tanstack/react-query'
import { useMemo } from 'react'

import OpportunityTable from '@/components/OpportunityTable'
import { EmptyState, Loading } from '@/components/ui'
import { api } from '@/services/api'
import type { OpportunityRow } from '@/types/api'

const TITLES: Record<string, { title: string; desc: string }> = {
  opportunities: {
    title: 'Scanner de Oportunidades',
    desc: 'Tokens ordenados pelo Opportunity Score ajustado pela confiança dos dados.',
  },
  new: {
    title: 'Novos Tokens',
    desc: 'Tokens descobertos nas últimas 24h pelo Discovery Engine.',
  },
  trending: {
    title: 'Trending',
    desc: 'Tokens com maior volume 24h monitorados.',
  },
  accumulation: {
    title: 'Acumulação',
    desc: 'Hipóteses de acumulação — pressão compradora com preço lateralizado.',
  },
  momentum: {
    title: 'Momentum',
    desc: 'Tokens em tendência de alta com aceleração de volume.',
  },
  reversal: {
    title: 'Reversão',
    desc: 'Tokens recuperando fluxo comprador após correções.',
  },
}

export default function TokenListPage({ mode }: { mode: string }) {
  const meta = TITLES[mode] ?? TITLES.opportunities

  const { data, isLoading } = useQuery({
    queryKey: ['token-list', mode],
    queryFn: () => api.opportunities({ limit: 300 }),
    refetchInterval: 20_000,
  })

  const rows = useMemo(() => {
    const all = data ?? []
    switch (mode) {
      case 'new':
        return [...all].sort(
          (a, b) => (a.age_minutes ?? 9e9) - (b.age_minutes ?? 9e9),
        )
      case 'trending':
        return [...all].sort(
          (a, b) => (b.last_volume_24h ?? 0) - (a.last_volume_24h ?? 0),
        )
      case 'accumulation':
        return all.filter(
          (t) =>
            (t.buy_pressure ?? 0) >= 0.6 &&
            Math.abs(t.price_change_h1 ?? 0) < 20 &&
            (t.volume_acceleration ?? 0) >= 1.2,
        )
      case 'momentum':
        return all.filter(
          (t) =>
            (t.price_change_h1 ?? 0) > 5 && (t.volume_acceleration ?? 0) >= 1.5,
        )
      case 'reversal':
        return all.filter(
          (t) =>
            (t.price_change_m5 ?? 0) > 0 &&
            (t.price_change_24h ?? 0) < -20 &&
            (t.buy_pressure ?? 0) >= 0.55,
        )
      default:
        return all
    }
  }, [data, mode]) as OpportunityRow[]

  return (
    <div className="space-y-4 p-6">
      <div>
        <h1 className="text-xl font-bold">{meta.title}</h1>
        <p className="text-sm text-muted">{meta.desc}</p>
      </div>
      {isLoading ? (
        <Loading />
      ) : rows.length ? (
        <OpportunityTable rows={rows} />
      ) : (
        <EmptyState message="Nenhum token nesta categoria ainda — o scanner precisa de mais dados." />
      )}
    </div>
  )
}

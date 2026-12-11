/** Layout principal — sidebar com as 22 páginas do menu (seção 18). */

import {
  Activity,
  AlertTriangle,
  Banknote,
  Bot,
  Brain,
  CandlestickChart,
  FlaskConical,
  Gauge,
  LayoutDashboard,
  ListOrdered,
  Radar,
  Repeat,
  Settings,
  Shield,
  Sparkles,
  TrendingUp,
  Trophy,
  Wallet,
  Wallet2,
  Waves,
  Zap,
} from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { clsx } from 'clsx'

import { useWebSocket } from '@/hooks/useWebSocket'

const MENU = [
  { to: '/', label: 'Visão Geral', icon: LayoutDashboard },
  { to: '/scanner', label: 'Scanner de Oportunidades', icon: Radar },
  { to: '/novos', label: 'Novos Tokens', icon: Sparkles },
  { to: '/trending', label: 'Trending', icon: TrendingUp },
  { to: '/acumulacao', label: 'Acumulação', icon: Waves },
  { to: '/momentum', label: 'Momentum', icon: Zap },
  { to: '/reversao', label: 'Reversão', icon: Repeat },
  { to: '/smart-money', label: 'Smart Money', icon: Brain },
  { to: '/whales', label: 'Monitor de Whales', icon: Activity },
  { to: '/carteiras', label: 'Carteiras Monitoradas', icon: Wallet },
  { to: '/seguranca', label: 'Análise de Segurança', icon: Shield },
  { to: '/paper-trading', label: 'Paper Trading', icon: Banknote },
  { to: '/robos', label: 'Robôs', icon: Bot },
  { to: '/posicoes', label: 'Posições Abertas', icon: ListOrdered },
  { to: '/historico', label: 'Histórico de Operações', icon: CandlestickChart },
  { to: '/backtesting', label: 'Backtesting', icon: FlaskConical },
  { to: '/machine-learning', label: 'Machine Learning', icon: Brain },
  { to: '/ranking', label: 'Ranking de Estratégias', icon: Trophy },
  { to: '/alertas', label: 'Alertas', icon: AlertTriangle },
  { to: '/configuracoes', label: 'Configurações', icon: Settings },
  { to: '/integracoes', label: 'APIs e Integrações', icon: Gauge },
  { to: '/logs', label: 'Logs do Sistema', icon: Wallet2 },
]

export default function Layout() {
  const { connected } = useWebSocket()

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <aside className="flex w-60 flex-col border-r border-border bg-surface">
        <div className="flex items-center gap-2 border-b border-border px-4 py-4">
          <Radar className="h-6 w-6 text-primary" />
          <div>
            <div className="text-sm font-bold tracking-wide">MIS</div>
            <div className="text-[10px] text-muted">Memecoin Intelligence</div>
          </div>
        </div>
        <nav className="flex-1 overflow-y-auto py-2">
          {MENU.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 px-4 py-2 text-[13px] transition-colors',
                  isActive
                    ? 'border-r-2 border-primary bg-surface2 text-primary'
                    : 'text-slate-400 hover:bg-surface2 hover:text-slate-200',
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className="truncate">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-border px-4 py-3">
          <div className="flex items-center gap-2 text-xs">
            <span
              className={clsx(
                'h-2 w-2 rounded-full',
                connected ? 'bg-up' : 'bg-down',
              )}
            />
            <span className="text-muted">
              {connected ? 'Tempo real conectado' : 'Reconectando…'}
            </span>
          </div>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  )
}

/** Primitivos de UI estilo shadcn — tema escuro. */

import { clsx } from 'clsx'
import type { ReactNode } from 'react'

export function Card({
  children,
  className,
}: {
  children: ReactNode
  className?: string
}) {
  return (
    <div className={clsx('rounded-lg border border-border bg-surface p-4', className)}>
      {children}
    </div>
  )
}

export function StatCard({
  title,
  value,
  subtitle,
  className,
}: {
  title: string
  value: ReactNode
  subtitle?: ReactNode
  className?: string
}) {
  return (
    <Card className={className}>
      <div className="text-xs uppercase tracking-wide text-muted">{title}</div>
      <div className="mt-1 text-2xl font-semibold font-mono">{value}</div>
      {subtitle && <div className="mt-1 text-xs text-muted">{subtitle}</div>}
    </Card>
  )
}

const badgeVariants: Record<string, string> = {
  default: 'bg-surface2 text-slate-300 border-border',
  up: 'bg-up/10 text-up border-up/30',
  down: 'bg-down/10 text-down border-down/30',
  warn: 'bg-warn/10 text-warn border-warn/30',
  primary: 'bg-primary/10 text-primary border-primary/30',
}

export function Badge({
  children,
  variant = 'default',
  className,
}: {
  children: ReactNode
  variant?: keyof typeof badgeVariants
  className?: string
}) {
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded border px-1.5 py-0.5 text-[11px] font-medium',
        badgeVariants[variant],
        className,
      )}
    >
      {children}
    </span>
  )
}

export function SecurityBadge({ status }: { status: string | null }) {
  const map: Record<string, { label: string; variant: keyof typeof badgeVariants }> = {
    approved: { label: 'Aprovado', variant: 'up' },
    attention: { label: 'Atenção', variant: 'warn' },
    high_risk: { label: 'Alto Risco', variant: 'down' },
    rejected: { label: 'Reprovado', variant: 'down' },
    insufficient_data: { label: 'Dados Insuf.', variant: 'default' },
    pending: { label: 'Pendente', variant: 'default' },
  }
  const cfg = map[status ?? 'pending'] ?? map.pending
  return <Badge variant={cfg.variant}>{cfg.label}</Badge>
}

export function ScoreBadge({ score, confidence }: { score: number | null; confidence?: number | null }) {
  if (score === null || score === undefined) return <span className="text-muted">—</span>
  const variant = score >= 85 ? 'up' : score >= 60 ? 'primary' : score >= 40 ? 'warn' : 'default'
  return (
    <div className="flex items-center gap-1">
      <Badge variant={variant as keyof typeof badgeVariants}>{score.toFixed(0)}</Badge>
      {confidence !== null && confidence !== undefined && confidence < 0.5 && (
        <span className="text-[10px] text-muted" title="confiança baixa">
          ⚠
        </span>
      )}
    </div>
  )
}

export function Loading() {
  return (
    <div className="flex h-32 items-center justify-center text-muted">
      <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      <span className="ml-3">Carregando dados reais…</span>
    </div>
  )
}

export function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex h-32 items-center justify-center rounded-lg border border-dashed border-border text-sm text-muted">
      {message}
    </div>
  )
}

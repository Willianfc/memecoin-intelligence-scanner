# ARCHITECTURE — MIS

## Diagrama lógico

```
┌─────────────────────────────────────────────────────────────┐
│                        FRONTEND (React)                      │
│  Vite + TS + Tailwind + TanStack Query + Recharts/Lightweight│
│        REST /api/v1/*        WebSocket /ws/live              │
└──────────────┬───────────────────────────────┬──────────────┘
               │ HTTP/WS                        │
┌──────────────▼───────────────────────────────▼──────────────┐
│                      BACKEND (FastAPI)                       │
│  api/v1 routers ── services ── repositories ── models        │
│                                                              │
│  AsyncIO workers (lifespan):                                 │
│   • DiscoveryEngine      (15s)  — novos tokens/pools         │
│   • SnapshotCollector    (30s)  — preço/vol/liq/txns         │
│   • IndicatorEngine      (60s)  — indicadores + scores       │
│   • StrategyRunner       (60s)  — sinais das 5 estratégias   │
│   • PaperTradingEngine   (30s)  — gestão de posições         │
│   • AlertDispatcher             — cooldown + dedup           │
│                                                              │
│  providers/   DexScreener · GeckoTerminal  (httpx async)     │
│  ratelimit/   token bucket + backoff + circuit breaker       │
│  blockchain/  RPC connectors (solana, evm) — progressivo     │
└──────────────┬───────────────────────────────────────────────┘
               │ SQLAlchemy async (aiosqlite)
┌──────────────▼───────────────────────────────────────────────┐
│                  SQLite (arquivo local ./data/mis.db)        │
│  tokens · token_pairs · token_snapshots · candles ·          │
│  transactions · wallets · security_checks ·                  │
│  opportunity_scores · strategies · paper_* · alerts ·        │
│  api_usage · system_logs ...                                 │
└──────────────────────────────────────────────────────────────┘
```

## Fluxo de dados

1. `DiscoveryEngine` consulta `/token-profiles/latest`, `/token-boosts/*` e `new_pools` do GeckoTerminal → upsert em `tokens`/`token_pairs` (identidade = chain_id + address).
2. `SnapshotCollector` faz batch em `/tokens/v1/{chain}/{addrs}` (até 30 por chamada) e grava `token_snapshots` — nunca sobrescreve histórico.
3. `IndicatorEngine` lê janelas de snapshots e grava `opportunity_scores` com breakdown por componente e `data_confidence`.
4. `StrategyRunner` avalia regras configuráveis (`strategy_configurations`) e emite `strategy_signals`.
5. `PaperTradingEngine` abre/gerencia posições simulando slippage, impacto de preço sobre liquidez, latência e falhas.
6. `AlertDispatcher` deduplica e emite alertas (DB + WS; Telegram/Discord opcionais).

## Prioridade dinâmica de coleta

Cada token recebe `collect_priority` (0–100):
- +40 posição aberta em paper trading
- +30 idade < 6h
- +20 aceleração de volume recente ≥ 2x
- −30 sem atividade em 24h
- −50 reprovado em segurança (monitoramento reduzido)

## Qualidade dos dados

Todo snapshot carrega `source`, `collected_at` (UTC) e flags de disponibilidade. `Data Confidence Score` = cobertura de campos essenciais na janela de cálculo. Valores desconhecidos permanecem `NULL`.

## Recuperação

Workers são idempotentes: no boot, retomam a partir do último snapshot/descoberta persistido (`collector_state`). Falhas de API ativam circuit breaker sem derrubar o processo.

## Segurança

- Segredos apenas em `.env` (nunca commitados, nunca logados, nunca expostos no frontend).
- Painel admin protegido por token (header `X-Admin-Token`) em `/api/v1/admin/*`.
- Sem chaves de carteira — sistema é read-only + simulação.

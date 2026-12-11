# IMPLEMENTATION STATUS — MIS

Última atualização: 2026-12-11 (validado em execução real)

## Legenda

- `[x]` concluído e testado
- `[~]` implementado, teste pendente
- `[ ]` pendente
- `[!]` bloqueado / indisponível (motivo registrado)

## Fase 1 — Infraestrutura

- [x] Estrutura do projeto
- [x] requirements.txt / .env.example
- [x] Settings (pydantic-settings) + logging estruturado
- [x] SQLite + SQLAlchemy async + 33 models (WAL, busy_timeout, UTCDateTime)
- [x] FastAPI boot + health check

## Fase 2 — Coleta de dados

- [x] Rate limiter (token bucket) + retry/backoff + circuit breaker
- [x] Provider DexScreener (profiles, boosts, tokens, pairs, search)
- [x] Provider GeckoTerminal (networks, new_pools, trending, ohlcv, trades)
- [x] Token Discovery Engine (loop 15s, dedup por chain+address)
- [x] Snapshot service (preço/volume/liquidez/txns a cada 30–60s)
- [x] Coletores de trades (2min) e candles OHLCV (3min)
- [x] Registro de uso de API (api_usage)

## Fase 3 — Quantitativo

- [x] Indicadores: VMC, AV, PC, FFL, CC, LMC, CH, TT
- [x] Técnicos: EMA 9/21/50, RSI, MACD, ATR, VWAP, Bollinger, S/R, volatilidade
- [x] Detector de acumulação (hipótese via evaluator)
- [x] Opportunity Score + Security Score + Data Confidence + Manipulation Risk
- [x] Explicabilidade da pontuação (texto pt-BR + breakdown + missing_fields)

## Fase 4 — Blockchain & Segurança

- [~] Conector RPC Solana (verificações via RugCheck; RPC direto pendente)
- [~] Conector RPC EVM (verificações via GoPlus; RPC direto pendente)
- [x] Security Engine (status: approved/attention/high_risk/rejected/insufficient)
- [!] Elysium — Chain ID/RPC/DEX não confirmados oficialmente ainda
- [!] HyperEVM — pendente verificação de cobertura nos providers

## Fase 5 — Dashboard

- [x] Scaffold Vite + React + TS + Tailwind (build de produção OK)
- [x] Visão Geral / Scanner / tabela com filtros e ordenação em todas as colunas
- [x] Página individual do token (gráficos Recharts + explicação do score)
- [x] WebSocket de atualizações (reconexão automática, ping 25s)
- [x] Páginas do menu (22 rotas + página do token)

## Fase 6 — Estratégias & Paper Trading

- [x] BOT 01 Early Launch / BOT 02 Accumulation Breakout / BOT 03 Reversal / BOT 04 Momentum / BOT 05 Smart Money Copy
- [x] Motor de simulação (fees, slippage, impacto, falhas, liquidez insuficiente)
- [x] Gestão de risco (SL, TP1-3, trailing, saídas parciais, limites)
- [x] Paper trading com dados reais + saldo virtual (paper_execute + paper_manage workers)

## Fase 7 — Smart Money

- [x] Registro de carteiras observadas em swaps
- [x] Métricas de performance por carteira (PnL FIFO, win rate, PF, ROI)
- [x] Qualificação somente com amostra mínima (≥5 trades fechados)
- [~] Detecção de acumulação conjunta (smart_money_count por token OK; clusters pendentes)

## Fase 8 — Backtesting

- [x] Engine cronológico sobre snapshots reais (sem look-ahead)
- [x] Métricas (win rate, PF, expectancy, MDD, MFE/MAE, equity curve)
- [x] Status honesto `insufficient_data` quando histórico é curto
- [x] Trigger via `POST /api/v1/backtests/{strategy_id}` (admin)

## Fase 9 — Machine Learning

- [ ] Pipeline de features + labels com horizonte temporal (models prontos, pipeline pendente)
- [ ] Treino versionado (somente com dados suficientes)
- [!] Ativo: NÃO — aguardando ~10k snapshots; `/api/v1/ml/status` reporta progresso

## Testes realizados

| Comando | Resultado |
|---------|-----------|
| `pytest tests -q` | 32 passed (indicators, scoring, technical) |
| `uvicorn app.main:app` | boot OK, 12 workers ativos sem erros |
| `GET /api/v1/overview` | 500+ tokens reais, providers OK, api_usage registrado |
| `GET /api/v1/tokens/opportunities` | linhas com preço/mcap/liquidez/volume reais + score + confidence |
| `POST /api/v1/backtests/1` | `insufficient_data` — comportamento honesto com histórico curto |
| `npm run build` (frontend) | build OK, 2368 módulos, sem erros TS |
| WAL + busy_timeout | eliminou `database is locked` entre workers |
| `_json_safe` | eliminou `numpy.bool_ is not JSON serializable` no scoring |
| flush pós-insert (WalletPosition) | eliminou UNIQUE constraint em wallet_positions |
| upsert por (chain,address) antes de criar | eliminou UNIQUE constraint em wallets |

## Pendências conhecidas

- RPC direto (Solana/web3) — hoje a segurança depende de GoPlus/RugCheck.
- Seed de `.env` real — o sistema roda com defaults (`ADMIN_TOKEN=change-me`).
- Elysium/HyperEVM — aguardando confirmação oficial de cobertura.
- Cluster de smart money (compras conjuntas) — detecção básica implementada
  via contagem por token; análise de grafos pendente.

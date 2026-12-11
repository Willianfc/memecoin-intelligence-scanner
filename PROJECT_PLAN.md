# PROJECT PLAN — Memecoin Intelligence Scanner (MIS)

## Visão

Plataforma autônoma de descoberta, monitoramento, classificação e pesquisa quantitativa de memecoins. Coleta dados reais de APIs públicas (DexScreener, GeckoTerminal), calcula indicadores quantitativos, gera Opportunity Score, executa estratégias em paper trading e prepara base para backtesting e machine learning.

## Decisões arquiteturais (registradas)

| Decisão | Escolha | Motivo |
|---|---|---|
| Containerização | **Sem Docker** (decisão do usuário) | Execução local direta; docker-compose mantido como opcional no futuro |
| Banco de dados | **SQLite via SQLAlchemy async (aiosqlite)** | Zero dependência externa; schema portável para PostgreSQL |
| Cache/Filas | **In-process (asyncio + token bucket)** | Sem Redis local; interface abstrata permite plugar Redis depois |
| Workers | **AsyncIO tasks no lifespan do FastAPI** | Processo único, recuperação de estado no boot |
| Frontend | React + TypeScript + Vite + Tailwind + TanStack Query + Recharts + Lightweight Charts | Stack solicitada |
| Timezone | UTC interno, exibição em America/Sao_Paulo | Requisito |
| ML | scikit-learn / LightGBM / XGBoost / Optuna — desativado até haver dados | Requisito |

## Fases

1. **Fase 1 — Infra**: estrutura, settings, logging, SQLite, models, FastAPI boot.
2. **Fase 2 — Coleta**: providers DexScreener/GeckoTerminal, rate limit, Token Discovery Engine, snapshots.
3. **Fase 3 — Quant**: indicadores (VMC, AV, PC, FFL, CC, LMC, CH, TT, técnicos), Opportunity Score.
4. **Fase 4 — Blockchain/Segurança**: conectores RPC (Solana/EVM), Security Engine.
5. **Fase 5 — Dashboard**: UI, ranking, filtros, gráficos, WebSocket, página do token.
6. **Fase 6 — Estratégias/Paper**: 5 bots, simulação de execução, gestão de risco.
7. **Fase 7 — Smart Money**: rastreio de carteiras, performance, ranking.
8. **Fase 8 — Backtesting**: engine cronológico, métricas, walk-forward.
9. **Fase 9 — ML**: features, treino versionado, calibração — somente com dados suficientes.
10. **Fase 10 — Produção**: testes, docs, backup.

## Prioridade de redes

1. Solana e Base (fase inicial — cobertura via DexScreener/GeckoTerminal).
2. BNB Chain, Ethereum, Avalanche, Arbitrum, Polygon (progressivo via APIs).
3. HyperEVM, Elysium — **pendente verificação oficial** de Chain ID/RPC/DEX antes de implementar. Não inventar endpoints.

## Princípios

- Nenhum dado fictício em produção; `NULL` para dados indisponíveis (nunca zero).
- Nenhuma operação financeira real; sem seed phrases/chaves privadas.
- Pontuações sempre explicáveis a partir dos dados disponíveis.
- Dados insuficientes identificados explicitamente.

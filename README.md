# MIS — Memecoin Intelligence Scanner

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

Plataforma de descoberta e análise quantitativa de memecoins com **dados reais de mercado**
(DexScreener + GeckoTerminal), scoring explicável, 5 estratégias de trading e
**paper trading com saldo virtual** — nenhum dinheiro real é movimentado.

## Princípios

- **Dados reais, execução virtual.** Preços, volumes e liquidez vêm de APIs públicas
  de mercado. Ordens, saldos e PnL são simulados localmente. Slippage e fees do paper
  trading são estimativas — nunca apresentados como execução real.
- **Sem Docker.** SQLite local + workers asyncio embutidos na aplicação.
- **`None` honesto.** Dado ausente permanece `null` — nunca é substituído por zero
  sem justificativa. Indicadores marcados como aproximação (ex.: pressão compradora
  por contagem) são identificados na API.
- **Identidade = chain + endereço.** Tokens nunca são identificados por símbolo.

## Arquitetura

```
backend/
  app/
    core/          settings (pydantic-settings), database (SQLAlchemy async + SQLite WAL),
                   clock, logging estruturado
    models/        33 tabelas: tokens, snapshots, transactions, candles, wallets,
                   security, scoring, strategies, paper trading, backtest, ML, alerts
    providers/     DexScreener + GeckoTerminal (rate limit, retry, circuit breaker)
    discovery/     engine de descoberta de tokens novos/boosted
    collectors/    snapshots (30s), trades (2min), candles (3min)
    indicators/    VMC, AV, PC, FFL, CC, CH, LMC, TT + técnicos (EMA/RSI/MACD/ATR/VWAP)
    scoring/       Opportunity Score 0-100 + confiança + manipulation risk
    strategies/    5 avaliadores + parâmetros versionados
    paper_trading/ execução virtual + gestão de posições (SL/TP/trailing/max_time)
    security/      GoPlus (EVM) + RugCheck (Solana)
    smart_money/   ingestão de carteiras, posições FIFO, qualificação por desempenho
    backtesting/   replay sobre snapshots reais com custos estimados
    notifications/ alertas com dedup/cooldown + WS broadcast + webhooks
    workers/       12 workers periódicos registrados no lifespan
    api/           REST /api/v1 + WebSocket /ws/live
frontend/        React 18 + TypeScript + Vite + Tailwind + Recharts + TanStack Query
                 22 páginas do menu + página do token + tabela de oportunidades
```

## Como rodar

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

A aplicação cria `data/mis.db` automaticamente, faz seed de chains e estratégias,
e inicia os 12 workers de coleta. Docs interativas em `http://127.0.0.1:8000/docs`.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

`http://localhost:5173` — o Vite faz proxy de `/api` e `/ws` para o backend.

### Testes

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests -q
```

## Configuração

Copie `.env.example` para `.env` e ajuste. Principais variáveis:

- `ADMIN_TOKEN` — protege endpoints `/api/v1/admin/*` e trigger de backtest.
- `ENABLED_CHAINS` — chains monitoradas (solana, base, bsc, ethereum…).
- `PAPER_*` — parâmetros do paper trading (saldo inicial, stop loss, TPs,
  trailing, tempo máximo, fees e slippage estimados).
- `TELEGRAM_BOT_TOKEN` / `DISCORD_WEBHOOK_URL` / `CUSTOM_WEBHOOK_URL` —
  canais opcionais de alerta (dedup + cooldown embutidos).

## Endpoints principais

| Rota | Descrição |
|------|-----------|
| `GET /api/v1/overview` | Estatísticas do dashboard + status dos workers |
| `GET /api/v1/tokens/opportunities` | Tabela de oportunidades ordenável |
| `GET /api/v1/tokens/{id}` | Detalhe do token (score, segurança, pools, sinais) |
| `GET /api/v1/tokens/{id}/candles` | OHLCV real coletado |
| `GET /api/v1/signals` | Sinais emitidos pelas estratégias |
| `GET /api/v1/paper/accounts|positions|trades|summary` | Paper trading |
| `GET /api/v1/strategies` | 5 estratégias + parâmetros ativos |
| `POST /api/v1/backtests/{strategy_id}` | Dispara backtest (admin) |
| `GET /api/v1/ml/status` | Status honesto do pipeline ML |
| `GET /api/v1/admin/*` | Chains, integrações, uso de API, logs, settings |
| `WS /ws/live` | Broadcast de oportunidades e alertas |

## Limitações conhecidas

- **Backtesting** requer histórico acumulado — com poucas horas de coleta retorna
  `insufficient_data` em vez de resultados enganosos.
- **ML** permanece desativado até ~10k snapshots coletados.
- **Smart money** só qualifica carteiras com ≥5 trades fechados observados —
  leva dias de coleta para as primeiras qualificações.
- **Pressão compradora** usa aproximação por contagem de transações quando o
  provider não informa volume de compra em USD — marcada `buy_pressure_is_approx`.
- Verificações de segurança (GoPlus/RugCheck) dependem de APIs públicas —
  ausência de flag não é garantia de segurança.

---

## ☕ Apoie o projeto

Este projeto é open-source e gratuito. Se ele te ajudou, considere apoiar —
ajuda a manter o desenvolvimento e novos bots chegando.

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/williandev)

**Doações em cripto**

| Moeda | Endereço |
|-------|----------|
| Solana (SOL) | `G72iZdL88jHPgU3N2nPACVea9vrXJnMPBEwFp7MKg1S3` |
| Ethereum (ETH) | `0x9B61b863a3B88feCb98F7530e6Caf7D620a35E6f` |
| Bitcoin (BTC) | `bc1qc7ds7jtypuc9tu09x8txvx5pfxaap8qtae7at7` |

**Contato:** willianfcamara.dev@gmail.com

## License

MIT — veja [LICENSE](LICENSE).

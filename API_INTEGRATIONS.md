# API INTEGRATIONS — MIS

Registro de integrações, status e limites. **Nenhum endpoint/contrato inventado.**

## DexScreener — https://api.dexscreener.com

Docs: https://docs.dexscreener.com/api/reference

| Endpoint | Uso | Limite oficial | Status |
|---|---|---|---|
| `GET /token-profiles/latest/v1` | Descoberta de tokens com perfil | 60 req/min | Integrado |
| `GET /token-boosts/latest/v1` | Tokens impulsionados recentes | 60 req/min | Integrado |
| `GET /token-boosts/top/v1` | Top impulsionados | 60 req/min | Integrado |
| `GET /tokens/v1/{chainId}/{tokenAddresses}` | Batch até 30 endereços — preço/mcap/liq/vol/txns | 300 req/min | Integrado |
| `GET /token-pairs/v1/{chainId}/{tokenAddress}` | Todas as pools de um token | 300 req/min | Integrado |
| `GET /latest/dex/pairs/{chainId}/{pairId}` | Detalhe de uma pool | 300 req/min | Integrado |
| `GET /latest/dex/search?q={query}` | Busca | 300 req/min | Integrado |

Observações: profiles/boosts NÃO representam todos os novos tokens — usados como fonte complementar. `pairCreatedAt` fornece idade da pool. `txns` traz contagens buys/sells por janela (m5,h1,h6,h24) — **não** traz valor financeiro por lado; FFL/PC exatos exigem trades (GeckoTerminal).

## GeckoTerminal — https://api.geckoterminal.com/api/v2

Docs: https://api.geckoterminal.com/docs/index.html

| Endpoint | Uso | Limite oficial | Status |
|---|---|---|---|
| `GET /networks` | Lista redes suportadas | ~30 req/min | Integrado |
| `GET /networks/new_pools` / `/{network}/new_pools` | Descoberta de pools novas | ~30 req/min | Integrado |
| `GET /networks/{network}/trending_pools` | Trending por rede | ~30 req/min | Integrado |
| `GET /networks/{network}/pools/{pool}` | Detalhe da pool | ~30 req/min | Integrado |
| `GET /networks/{network}/pools/{pool}/trades` | Swaps com valor USD por lado | ~30 req/min | Integrado |
| `GET /networks/{network}/pools/{pool}/ohlcv/{timeframe}` | Candles reais | ~30 req/min | Integrado |

Mapeamento de rede (verificado em `/networks`): `solana`, `base`, `bsc`, `eth`, `avax`, `arbitrum`, `polygon_pos`. Cobertura para `hyperevm`/`elysium` a confirmar em runtime.

## Blockchain RPC

| Rede | Tipo | Endpoint | Status |
|---|---|---|---|
| Solana | JSON-RPC | configurável via `SOLANA_RPC_URL` (default público: https://api.mainnet-beta.solana.com) | Conector base |
| Base | EVM JSON-RPC | configurável via `BASE_RPC_URL` (default: https://mainnet.base.org) | Conector base |
| Demais EVM | via `CHAIN_RPC_URLS` | progressivo | Pendente |

## Integrações opcionais (adaptadores preparados, não obrigatórias)

| Serviço | Uso previsto | Credencial | Status |
|---|---|---|---|
| GoPlus | Security (honeypot, taxas, permissões) | não requer chave | Adaptador planejado |
| RugCheck | Segurança Solana | não requer chave | Adaptador planejado |
| Birdeye | Holders, trades Solana/EVM | requer API key | Planejado |
| Helius | RPC/enhanced Solana | requer API key | Planejado |
| GMGN | Smart money | sem API pública oficial documentada | Indisponível |
| Nansen | Smart money | pago | Indisponível (sem credencial) |
| Bubblemaps | Distribuição | API key | Planejado |
| Bitquery | On-chain analytics | API key | Planejado |
| DEXTools | Dados de pares | API key | Planejado |

Quando sem credencial/cobertura: dashboard exibe "indisponível" — nunca dados inventados.

## Rate limiting

Token bucket por provedor + concorrência limitada + exponential backoff em 429/5xx + circuit breaker (abre após N falhas consecutivas, meia-abertura para probe). Consumo registrado em `api_usage`.

# PROJETO: TRADER INTELLIGENCE BOT
## Plataforma de monitoramento de wallets, engenharia reversa de estratégias e paper trading multichain

Você será o engenheiro de software responsável por desenvolver um sistema completo de inteligência de mercado para criptomoedas, com foco inicial em memecoins e operações de DEX.

O sistema deverá monitorar carteiras públicas de traders lucrativos, reconstruir suas operações, buscar seu histórico on-chain, capturar indicadores de mercado no momento das entradas e saídas, identificar padrões estatísticos e testar estratégias com capital virtual.

**IMPORTANTE:**
- Desenvolva um sistema real e funcional, não apenas um protótipo visual.
- Não utilize Docker.
- O projeto deverá funcionar localmente e posteriormente em um servidor Linux Ubuntu.
- Não reescreva arquivos inteiros sem necessidade.
- Desenvolva em fases, mantendo o sistema executável ao final de cada fase.
- Não implemente execução de ordens reais nesta versão.
- Todo o capital utilizado será virtual.
- Não invente dados, operações, lucros, indicadores ou resultados.
- Quando um dado não estiver disponível, registre essa ausência explicitamente.

---

# 1. OBJETIVO PRINCIPAL

Criar um bot que observe traders on-chain e tente descobrir suas estratégias.

O sistema deverá responder perguntas como:

1. Quais wallets realmente apresentam lucro consistente?
2. Quais tokens essas wallets compram?
3. Em que momento entram?
4. Em que momento vendem?
5. Quanto tempo permanecem posicionadas?
6. Qual era o market cap no momento da entrada?
7. Como estava a liquidez?
8. Como estava o volume?
9. Quantos compradores e vendedores existiam?
10. Como estava a distribuição dos holders?
11. Existia aumento de liquidez ou volume antes da entrada?
12. Existia rompimento, pullback ou sobrevenda?
13. A wallet compra antes de grandes movimentos?
14. Outras wallets lucrativas compraram o mesmo token?
15. Quais características aparecem frequentemente nas operações vencedoras?
16. Quais características aparecem nas operações perdedoras?
17. É possível identificar uma estratégia que possa ser reproduzida por um algoritmo?

O sistema deverá aprender com operações históricas e continuar coletando dados em tempo real.

Não tentar descobrir pensamentos pessoais do trader. O objetivo é identificar condições observáveis e estatisticamente associadas às decisões de entrada e saída.

---

# 2. TECNOLOGIAS OBRIGATÓRIAS

## Backend
- Python 3.11 ou superior.
- FastAPI.
- Asyncio para processamento assíncrono.
- SQLAlchemy.
- Pydantic.
- WebSocket.
- APScheduler ou solução equivalente para tarefas periódicas.
- Pandas e NumPy para análise.
- SciPy e scikit-learn para estatística e identificação de padrões, quando necessário.

## Banco de dados
- PostgreSQL.
- TimescaleDB opcional, caso esteja disponível.
- Redis opcional para filas e eventos em tempo real.
- O sistema deverá funcionar sem Redis, utilizando uma alternativa interna quando não estiver configurado.

## Frontend
- React.
- TypeScript.
- Vite.
- Tailwind CSS.
- Recharts para gráficos.
- TanStack Query para gerenciamento de requisições.
- WebSocket para atualizações em tempo real.

## Infraestrutura
- Sem Docker.
- Sem dependência obrigatória de serviços pagos.
- Configuração por arquivo `.env`.
- Compatibilidade com Ubuntu Linux.
- Execução local por comandos simples.
- Preparação para execução por systemd ou PM2, conforme o componente.

---

# 3. FONTES DE DADOS E INTEGRAÇÕES

Criar uma arquitetura de adaptadores para permitir trocar ou adicionar provedores sem reescrever o sistema.

## Solana — primeira rede implementada

### Helius
Utilizar para:
- Monitorar transações.
- Detectar swaps.
- Interpretar transações.
- Identificar transferências.
- Monitorar endereços.
- Receber eventos em tempo real.

Site:
https://www.helius.dev/

### Birdeye
Utilizar para:
- Preço.
- OHLCV.
- Market cap, quando disponível.
- FDV.
- Liquidez.
- Volume.
- Quantidade de compradores e vendedores.
- Histórico de liquidez.
- Dados de holders e fluxo de tokens, conforme disponibilidade da API.

Documentação:
https://docs.birdeye.so/

### Bitquery
Utilizar para:
- Histórico de transações.
- Histórico de DEX trades.
- PnL de wallets.
- Dados multichain.
- Operações em tempo real.
- Reconstrução histórica de operações.

Documentação:
https://docs.bitquery.io/

### Solana Tracker
Utilizar como fonte complementar para:
- Histórico de wallets.
- Trades.
- PnL.
- Tokens.
- Dados de mercado.

Documentação:
https://www.solanatracker.io/data-api

### DexScreener
Utilizar para:
- Descoberta de pares.
- Informações dos pools.
- Preço.
- Liquidez.
- Volume.
- Identificação de novos pares.

Documentação:
https://docs.dexscreener.com/

**Regras de integração:**
- Não exigir todas as APIs para iniciar o projeto.
- Permitir cadastrar chaves individualmente.
- Exibir no painel quais provedores estão conectados.
- Registrar erros, limites e falhas de cada provedor.
- Implementar cache para evitar requisições desnecessárias.
- Respeitar rate limits.
- Não simular dados de provedores indisponíveis.
- Criar uma camada de normalização para que diferentes provedores alimentem o mesmo modelo de dados.

---

# 4. WALLETS INICIAIS PARA MONITORAMENTO

Cadastrar inicialmente as seguintes carteiras como candidatas à investigação.

IMPORTANTE: os endereços e métricas abaixo são pontos de partida provenientes de rastreadores públicos. Não considerar os resultados financeiros como auditados. O sistema deverá verificar as transações on-chain e reconstruir o histórico independentemente.

## Wallet 1 — Decu

Rede: Solana

Endereço:
4vw54BmAogeRV3vPKWyFet5yf8DTLcREzdSzx4rw9Ud9

Referência:
https://kolexplorer.com/kol/decu

Explorer:
https://solscan.io/account/4vw54BmAogeRV3vPKWyFet5yf8DTLcREzdSzx4rw9Ud9

Métricas reportadas anteriormente:
- Aproximadamente US$1,21 milhão de lucro realizado em 90 dias.
- Win rate reportado de 70,9%.
- Holding mediano de aproximadamente 17 segundos.
- Mais de 11 mil operações reportadas.

## Wallet 2 — Cented

Rede: Solana

Endereço:
CyaE1VxvBrahnPWkqm5VsdCvyS2QmNht2UFrKJHga54o

Referência:
https://kolexplorer.com/kol/cented

Explorer:
https://solscan.io/account/CyaE1VxvBrahnPWkqm5VsdCvyS2QmNht2UFrKJHga54o

Métricas reportadas anteriormente:
- Aproximadamente US$1,24 milhão de lucro realizado em 90 dias.
- Win rate reportado de 53%.
- Holding mediano de aproximadamente 17 segundos.
- Mais de 13 mil operações reportadas.

## Wallet 3 — BNB Chain

Endereço:
0xa81b24db73267eaa56a606f4e7a93ad28a4f7e0c

Referência:
https://dextrading.com/wallet/0xa81b24db73267eaa56a606f4e7a93ad28a4f7e0c/bsc

## Wallet 4 — Base

Endereço:
0xcd896b3323ae0f28d2bd5cafa47e1dc92d6f0576

Referência:
https://dextrading.com/wallet/0xcd896b3323ae0f28d2bd5cafa47e1dc92d6f0576/base

## Wallet 5 — Ethereum

Endereço:
0xec54e2a6d83efe7e566cf24a4808d9d4f0d1068c

Referência:
https://dextrading.com/wallet/0xec54e2a6d83efe7e566cf24a4808d9d4f0d1068c/eth

## Unipcs / Bonk Guy

Endereço atribuído por rastreador, ainda não confirmado como pertencente ao trader:

5M8ACGKEXG1ojKDTMH3sMqhTihTgHYMSsZc6W8i7QW3Y

Referência:
https://subglow.io/trader/5M8ACGKEXG1ojKDTMH3sMqhTihTgHYMSsZc6W8i7QW3Y

Não tratar a atribuição como propriedade comprovada.

## Cadastro de wallets

Criar funcionalidades para:
- Adicionar wallet manualmente.
- Selecionar a blockchain.
- Definir apelido.
- Informar origem da identificação.
- Ativar ou desativar monitoramento.
- Exibir histórico.
- Exibir lucro e prejuízo reconstruídos.
- Comparar wallets.
- Identificar wallets que compram os mesmos tokens.
- Registrar confiança na atribuição da identidade.
- Registrar observações e evidências.

Permitir adicionar novas redes e carteiras futuramente.

---

# 5. FASE 1 — WALLET INTELLIGENCE

Esta é a primeira fase de implementação.

O sistema deverá monitorar as wallets cadastradas e detectar suas movimentações.

## Funcionalidades

1. Monitoramento em tempo real.
2. Consulta de histórico anterior.
3. Identificação de compras.
4. Identificação de vendas.
5. Identificação de swaps.
6. Identificação de transferências.
7. Identificação de depósitos e retiradas.
8. Identificação de tokens recebidos por airdrop.
9. Identificação de taxas.
10. Reconstrução de posições abertas e encerradas.

Não classificar toda transferência de token como compra ou venda.

É necessário interpretar corretamente:
- Swaps diretos.
- Swaps com múltiplos roteadores.
- Jupiter e outros agregadores.
- Tokens com múltiplas contas associadas.
- Wrapped SOL.
- Decimais dos tokens.
- Taxas de rede.
- Priority fees.
- Transferências entre wallets do mesmo proprietário, quando identificáveis.

## Reconstrução de posições

Para cada wallet e token, reconstruir:

- Quantidade comprada.
- Quantidade vendida.
- Preço médio de entrada.
- Preço médio de saída.
- Valor investido.
- Valor recebido.
- Quantidade atualmente mantida.
- Lucro realizado.
- Lucro não realizado.
- Taxas.
- Tempo de permanência.
- ROI.
- Histórico completo de entradas e saídas.

Implementar contabilização FIFO como método padrão e permitir comparação com custo médio.

Transferências devem ser tratadas separadamente. Quando não for possível determinar se são movimentações internas ou operações econômicas, marcar como incertas e não classificá-las automaticamente como lucro ou prejuízo.

## Histórico retroativo

Implementar uma rotina que busque operações antigas das wallets.

O usuário deverá poder selecionar:
- Últimos 7 dias.
- Últimos 30 dias.
- Últimos 90 dias.
- Últimos 180 dias.
- Todo o histórico disponível.

O sistema deverá:
- Buscar transações paginadas.
- Processar lotes.
- Evitar duplicação.
- Salvar checkpoint de progresso.
- Retomar após interrupções.
- Exibir quantas transações foram encontradas e processadas.
- Exibir a cobertura histórica disponível.
- Registrar transações que não puderam ser interpretadas.

Não presumir que todos os provedores possuem histórico ilimitado. Se houver limitações de API ou custo, apresentar isso no painel.

## Resultado esperado

Uma tela de wallets com:
- Nome.
- Rede.
- Endereço.
- Status.
- Última atividade.
- Total de operações.
- Posições abertas.
- Lucro realizado.
- PnL não realizado.
- Win rate.
- ROI.
- Tempo médio de posição.
- Histórico de operações.

---

# 6. FASE 2 — MARKET INTELLIGENCE

Sempre que uma wallet comprar ou vender um token, registrar o máximo possível de informações sobre o mercado naquele instante.

Essa é uma das partes mais importantes do projeto.

O sistema deverá relacionar cada operação com um snapshot de mercado.

## Informações de valuation

- Market cap.
- FDV.
- Supply total.
- Circulating supply, quando disponível.
- Preço do token.
- Variação de preço em 1 minuto.
- Variação em 5 minutos.
- Variação em 15 minutos.
- Variação em 1 hora.
- Variação em 4 horas.
- Variação em 24 horas.

Registrar a origem e a confiança dos dados de supply e market cap. Não tratar FDV como market cap.

## Liquidez

- Liquidez total do par.
- Reservas dos pools.
- Variação de liquidez.
- Entradas e retiradas de liquidez.
- Liquidez disponível para compra.
- Liquidez disponível para venda.
- Slippage estimado.
- Impacto de preço para ordens de US$100.
- Impacto de preço para ordens de US$500.
- Impacto de preço para ordens de US$1.000.

## Volume e fluxo

- Volume de compra.
- Volume de venda.
- Volume líquido.
- Quantidade de compradores.
- Quantidade de vendedores.
- Compradores únicos.
- Vendedores únicos.
- Tamanho médio das compras.
- Tamanho médio das vendas.
- Frequência de transações.
- Crescimento do volume.
- Aceleração de compras.

## Distribuição de holders

- Quantidade de holders.
- Concentração dos principais holders.
- Participação dos 10 maiores.
- Participação dos 20 maiores.
- Participação dos 50 maiores.
- Novas wallets compradoras.
- Wallets que estão vendendo.
- Mudança de concentração.
- Movimentação de grandes carteiras.

Separar wallets de pools, exchanges, programas e contratos conhecidos antes de calcular concentração.

## Indicadores técnicos

Calcular quando houver histórico suficiente:

- RSI 7.
- RSI 14.
- RSI 21.
- EMA 9.
- EMA 21.
- EMA 50.
- EMA 200.
- VWAP.
- MACD.
- ATR.
- Bandas de Bollinger.
- Relative Volume.
- OBV.
- Variação percentual.
- Momentum.
- Distância em relação às médias.

Utilizar candles de 1 minuto, 5 minutos, 15 minutos, 1 hora e 4 horas, conforme disponibilidade.

## Microestrutura e livro de ofertas

Identificar automaticamente o tipo de mercado.

Em DEXs AMM, como Raydium:
- Não presumir que exista um livro tradicional.
- Usar reservas do pool.
- Calcular curva de preço.
- Simular cotação.
- Medir slippage.
- Calcular profundidade econômica.

Em exchanges descentralizadas com CLOB, como OpenBook e Phoenix:
- Spread bid/ask.
- Profundidade de compra.
- Profundidade de venda.
- Imbalance.
- Quantidade de ordens.
- Liquidez por nível.
- Impacto estimado de uma ordem.

Nunca apresentar uma métrica de order book quando o mercado utiliza apenas um AMM.

## Snapshot temporal

Cada snapshot deverá registrar:
- Timestamp UTC.
- Timestamp do evento.
- Slot ou bloco.
- Hash da transação.
- Token.
- Par.
- Pool.
- Preço.
- Liquidez.
- Volume.
- Indicadores.
- Fonte dos dados.
- Qualidade dos dados.

Regra crítica:

Não utilizar dados atuais para preencher o passado como se fossem dados históricos.

Quando não existir snapshot histórico exato, registrar que o campo está indisponível ou é uma estimativa. Diferenciar dados históricos reais, reconstruídos e estimados.

---

# 7. FASE 3 — STRATEGY DISCOVERY

Criar um módulo responsável por estudar o comportamento das wallets.

O objetivo é descobrir padrões que aparecem em operações lucrativas e comparar com operações perdedoras.

## Análise das entradas

Investigar:
- Market cap na entrada.
- Liquidez na entrada.
- Volume na entrada.
- Crescimento do volume.
- Quantidade de compradores.
- Relação compra/venda.
- RSI.
- EMA.
- VWAP.
- MACD.
- ATR.
- Variação recente.
- Concentração de holders.
- Novos holders.
- Entrada de outras wallets lucrativas.
- Alterações recentes no pool.
- Tempo desde a criação do par.
- Volatilidade.
- Spread e slippage.

## Análise das saídas

Investigar:
- Tempo até a saída.
- Percentual de lucro.
- Percentual de prejuízo.
- Volume no momento da saída.
- Alteração de liquidez.
- Mudança no fluxo comprador.
- Alteração de holders.
- Queda de momentum.
- Rompimento de suporte.
- RSI.
- VWAP.
- ATR.
- Movimentação de outras wallets.

## Comparação entre operações

Comparar:
- Operações vencedoras.
- Operações perdedoras.
- Operações encerradas no zero.
- Operações ainda abertas.

Encontrar características recorrentes.

Exemplos de hipóteses que o sistema deverá investigar:
- A wallet costuma entrar quando o volume começa a acelerar?
- Compra tokens com market cap muito baixo?
- Entra após uma queda forte?
- Compra durante rompimentos?
- Compra quando a liquidez aumenta?
- Vende quando o volume comprador diminui?
- Costuma realizar lucro em determinados percentuais?
- Faz várias entradas no mesmo token?
- Opera sempre em determinados horários?
- Tem preferência por pools recém-criados?
- Existe relação entre suas compras e outras wallets?

Não programar essas hipóteses como verdades. Testá-las contra os dados.

## Estatística

Implementar:
- Frequência dos padrões.
- Taxa de sucesso.
- ROI médio.
- ROI mediano.
- Expectativa matemática.
- Profit factor.
- Drawdown.
- Tempo médio de holding.
- Distribuição dos resultados.
- Intervalos de confiança, quando aplicáveis.
- Comparação entre grupos de operações.

Evitar conclusões baseadas em poucas operações.

Separar dados de treinamento e teste por tempo. Evitar vazamento de dados futuros (lookahead bias).

## Descoberta automática

O sistema deverá agrupar operações com características semelhantes e gerar hipóteses de estratégia.

Utilizar inicialmente:
- Regras estatísticas.
- Agrupamento.
- Correlações.
- Árvores de decisão interpretáveis.
- Modelos simples de classificação, quando houver amostra suficiente.

A IA poderá ajudar a explicar os padrões encontrados, mas não deverá inventar conclusões nem substituir a validação estatística.

Cada descoberta deverá apresentar:
- Descrição.
- Quantidade de operações analisadas.
- Período.
- Taxa de sucesso.
- Resultado médio.
- Resultado mediano.
- Risco observado.
- Evidências.
- Limitações.
- Confiança estatística.

---

# 8. FASE 4 — CROSS-WALLET INTELLIGENCE

Criar um módulo que compare o comportamento de todas as wallets monitoradas.

Exemplo:

Decu compra TOKEN X.
Cented compra TOKEN X.
Outra wallet compra TOKEN X.

O sistema deverá registrar:
- Qual wallet comprou primeiro.
- Diferença de tempo entre compras.
- Preço de cada entrada.
- Market cap de cada entrada.
- Liquidez naquele momento.
- Volume.
- Preço posterior.
- Resultado de cada wallet.
- Comportamento das demais wallets.

Criar um indicador de consenso entre wallets.

O consenso não deverá ser tratado automaticamente como sinal de compra.

Também deverá registrar os casos em que várias wallets compraram o mesmo token e o preço caiu.

Investigar:
- Wallets que operam juntas.
- Wallets que entram antes das demais.
- Wallets que aparecem somente depois da valorização.
- Wallets que saem antes das demais.
- Grupos de carteiras com padrões semelhantes.

Não afirmar que carteiras pertencem à mesma pessoa sem evidência suficiente.

---

# 9. FASE 5 — SIGNAL ENGINE

Depois que houver dados suficientes, criar um mecanismo de sinais.

O sistema deverá comparar as condições atuais do mercado com os padrões históricos descobertos.

Exemplo:

Uma wallet monitorada compra determinado token.

O sistema verifica:
- O padrão histórico de entrada dessa wallet.
- Market cap atual.
- Liquidez.
- Volume.
- RSI.
- VWAP.
- Momentum.
- Distribuição de holders.
- Slippage.
- Outras wallets comprando o mesmo token.
- Condições históricas semelhantes.

O sistema deverá produzir um sinal explicável.

## Informações do sinal

- Token.
- Par.
- Rede.
- Preço atual.
- Market cap.
- Liquidez.
- Wallet de referência.
- Motivo do sinal.
- Padrões identificados.
- Indicadores.
- Riscos.
- Preço de referência.
- Cenários de saída.
- Confiança estatística.
- Data e hora.

Não gerar sinais apenas porque uma wallet comprou.

Exigir validação mínima de liquidez, qualidade dos dados e condições de mercado.

Criar estados:
- Observando.
- Candidato.
- Sinal confirmado.
- Sinal cancelado.
- Em simulação.
- Encerrado.

---

# 10. FASE 6 — PAPER TRADING COM US$100 POR PAR

Esta é uma exigência central.

O sistema terá um capital virtual de **US$100 para cada par monitorado e habilitado para simulação**.

Exemplo:

TOKEN A/USDC: US$100 virtuais.

TOKEN B/SOL: US$100 virtuais.

TOKEN C/USDT: US$100 virtuais.

Cada par terá seu próprio saldo e histórico de simulação.

O capital não será compartilhado entre pares.

Não utilizar dinheiro real e não assinar transações reais.

## Funcionamento

Quando o Signal Engine gerar um sinal elegível:
1. Verificar se o par possui saldo virtual disponível.
2. Verificar se não existe posição virtual incompatível.
3. Consultar cotação executável.
4. Calcular slippage.
5. Considerar taxas.
6. Registrar a entrada simulada.
7. Monitorar o preço.
8. Aplicar as regras de saída.
9. Registrar o resultado.
10. Atualizar o saldo virtual.

## Configuração

Permitir configurar:
- Capital inicial por par: US$100.
- Percentual máximo por operação.
- Número máximo de posições.
- Stop-loss.
- Take-profit.
- Trailing stop.
- Tempo máximo de posição.
- Slippage máximo.
- Taxas estimadas.
- Atraso entre sinal e execução.

Não assumir que os US$100 precisam ser utilizados integralmente em uma operação.

Criar uma configuração padrão conservadora e permitir alteração no painel.

## Testes de atraso

Simular entradas com:
- 0 segundo.
- 5 segundos.
- 15 segundos.
- 30 segundos.

Isso permitirá descobrir se copiar uma wallet ainda seria lucrativo depois do atraso de detecção.

## Resultados

Para cada par, exibir:
- Saldo inicial.
- Saldo atual.
- Capital investido.
- PnL realizado.
- PnL não realizado.
- ROI.
- Número de operações.
- Win rate.
- Profit factor.
- Drawdown.
- Taxas.
- Slippage.
- Melhor operação.
- Pior operação.

Criar histórico detalhado de todas as operações virtuais.

---

# 11. FASE 7 — BACKTESTING HISTÓRICO

Criar um mecanismo para testar estratégias descobertas usando dados antigos.

Permitir selecionar:
- Wallet.
- Token.
- Par.
- Rede.
- Período.
- Estratégia.
- Indicadores.
- Capital virtual.
- Regras de entrada.
- Regras de saída.
- Taxas.
- Slippage.
- Atraso de execução.

O backtest deverá simular o comportamento do algoritmo com informações disponíveis naquele momento.

Não utilizar o preço futuro para decidir uma entrada passada.

Se não houver dados históricos suficientes, informar isso e não fabricar candles ou snapshots.

Comparar:
- Estratégia identificada.
- Compra e manutenção (buy and hold), quando aplicável.
- Seguir a wallet sem atraso.
- Seguir a wallet com atrasos de 5, 15 e 30 segundos.
- Estratégia de referência simples.

Apresentar:
- Curva de capital.
- Lucro líquido.
- ROI.
- Drawdown.
- Win rate.
- Profit factor.
- Expectativa por trade.
- Número de operações.
- Taxas.
- Slippage.
- Resultados por período.

Permitir salvar versões das estratégias e comparar seus resultados.

---

# 12. FASE 8 — PAINEL REACT

Criar uma interface profissional, moderna e responsiva.

Tema escuro como padrão, com opção de tema claro.

O frontend deverá receber atualizações em tempo real via WebSocket.

## Dashboard principal

Exibir:
- Quantidade de wallets monitoradas.
- Wallets ativas.
- Posições abertas.
- Operações recentes.
- Lucro realizado reconstruído.
- PnL não realizado.
- Sinais ativos.
- Pares em observação.
- Capital virtual total.
- Resultado do paper trading.

Não misturar lucros históricos de traders com lucros virtuais do bot.

## Tela de wallets

Tabela com:
- Nome.
- Endereço.
- Rede.
- PnL.
- ROI.
- Win rate.
- Operações.
- Posições abertas.
- Última atividade.

Permitir abrir detalhes da wallet.

## Detalhes da wallet

Exibir:
- Histórico de transações.
- Compras e vendas.
- Posições abertas.
- Tokens operados.
- Resultado por token.
- Duração das operações.
- Gráficos de PnL.
- Indicadores das entradas.
- Indicadores das saídas.
- Distribuição dos resultados.
- Estratégias e padrões identificados.

## Tela de operações em tempo real

Mostrar:
- Wallet.
- Token.
- Par.
- Compra ou venda.
- Quantidade.
- Preço.
- Valor em USD.
- Horário.
- Hash da transação.
- Estado da reconstrução.

## Tela de token

Ao clicar em um token, exibir:
- Gráfico de preço.
- Market cap.
- FDV.
- Liquidez.
- Volume.
- Compradores e vendedores.
- Holders.
- Indicadores técnicos.
- Histórico de pools.
- Operações das wallets monitoradas.
- Entradas e saídas.
- Snapshots históricos disponíveis.

## Tela de estratégias

Exibir:
- Estratégias descobertas.
- Padrões de entrada.
- Padrões de saída.
- Estatísticas.
- Operações vencedoras.
- Operações perdedoras.
- Comparação de estratégias.
- Confiança e limitações das descobertas.

## Tela de consenso

Exibir tokens comprados por múltiplas wallets e a sequência cronológica das entradas.

## Tela de paper trading

Exibir:
- Pares.
- Saldo virtual de US$100 por par.
- Posições virtuais.
- Histórico.
- Lucro e prejuízo.
- Gráficos.
- Resultados por estratégia.
- Comparação dos atrasos de execução.

## Tela de configurações

Permitir:
- Cadastrar APIs.
- Testar conexões.
- Adicionar wallets.
- Ativar e desativar redes.
- Configurar monitoramento.
- Configurar paper trading.
- Configurar Telegram.
- Configurar intervalos de atualização.

---

# 13. ALERTAS TELEGRAM

Implementar integração opcional com Telegram.

Permitir configurar:
- Bot token.
- Chat ID.

Enviar notificações para:
- Nova compra de wallet monitorada.
- Venda de wallet monitorada.
- Nova posição identificada.
- Posição encerrada.
- Nova descoberta de estratégia.
- Múltiplas wallets comprando o mesmo token.
- Sinal gerado.
- Entrada virtual.
- Saída virtual.
- Stop-loss virtual.
- Take-profit virtual.
- Erro de conexão ou falha de dados.

As mensagens deverão conter informações suficientes para identificar a operação e abrir o painel correspondente.

---

# 14. ESTRUTURA DO BANCO DE DADOS

Utilizar PostgreSQL com SQLAlchemy e migrations via Alembic.

Criar pelo menos as seguintes entidades:

## wallets
- id
- name
- address
- blockchain
- identity_confidence
- source
- notes
- active
- created_at

## transactions
- id
- blockchain
- signature
- wallet_id
- block_number
- slot
- timestamp
- transaction_type
- status
- raw_data
- parser_version
- created_at

Criar restrição de unicidade adequada para impedir transações duplicadas.

## trades
- id
- wallet_id
- transaction_id
- token_in
- token_out
- pair
- side
- amount_in
- amount_out
- price_usd
- value_usd
- fee_usd
- slippage_estimated
- timestamp
- confidence
- created_at

## positions
- id
- wallet_id
- token_address
- blockchain
- quantity
- average_entry_price
- realized_pnl
- unrealized_pnl
- status
- opened_at
- closed_at

## position_events
- id
- position_id
- trade_id
- event_type
- quantity
- price
- timestamp

## market_snapshots
- id
- token_address
- pair
- blockchain
- timestamp
- slot
- transaction_signature
- price
- market_cap
- fdv
- liquidity
- volume_1m
- volume_5m
- volume_15m
- buyers
- sellers
- unique_buyers
- unique_sellers
- supply
- source
- data_quality

## indicators
- id
- token_address
- pair
- timeframe
- timestamp
- rsi_7
- rsi_14
- rsi_21
- ema_9
- ema_21
- ema_50
- ema_200
- vwap
- macd
- atr
- bollinger_upper
- bollinger_lower
- relative_volume
- obv

## liquidity_history
- id
- token_address
- pair
- pool_address
- liquidity
- reserve_token
- reserve_quote
- timestamp
- source

## holder_snapshots
- id
- token_address
- timestamp
- holder_count
- top_10_concentration
- top_20_concentration
- top_50_concentration
- source

## strategy_patterns
- id
- name
- description
- conditions
- sample_size
- win_rate
- average_roi
- median_roi
- profit_factor
- max_drawdown
- confidence
- period_start
- period_end
- created_at

## signals
- id
- token_address
- pair
- blockchain
- strategy_id
- reference_wallet_id
- signal_type
- confidence
- explanation
- status
- created_at

## paper_accounts
- id
- pair
- blockchain
- initial_balance_usd
- current_balance_usd
- active
- created_at

## paper_positions
- id
- paper_account_id
- token_address
- quantity
- entry_price
- current_price
- invested_usd
- unrealized_pnl
- status
- opened_at
- closed_at

## paper_trades
- id
- paper_account_id
- signal_id
- token_address
- side
- quantity
- execution_price
- fee_usd
- slippage_usd
- realized_pnl
- execution_delay_seconds
- timestamp

## provider_events
- id
- provider
- event_type
- status
- error_message
- timestamp

## backtests
- id
- name
- strategy_id
- parameters
- period_start
- period_end
- results
- created_at

Criar índices para:
- Endereço da wallet.
- Token.
- Par.
- Blockchain.
- Timestamp.
- Hash da transação.
- Status de posição.

Utilizar migrations e nunca depender de criação manual de tabelas.

---

# 15. ARQUITETURA DE PASTAS

Criar estrutura modular semelhante a:

backend/
  app/
    main.py
    core/
      config.py
      database.py
      logging.py
      security.py
    api/
      routes/
      websocket/
    models/
    schemas/
    repositories/
    services/
      wallet_monitor/
      transaction_parser/
      position_engine/
      market_data/
      indicators/
      strategy_discovery/
      cross_wallet/
      signal_engine/
      paper_trading/
      backtesting/
      notifications/
    providers/
      base.py
      helius/
      birdeye/
      bitquery/
      solana_tracker/
      dexscreener/
    workers/
    tests/
  alembic/
  requirements.txt
  .env.example

frontend/
  src/
    api/
    components/
    hooks/
    layouts/
    pages/
    charts/
    types/
    utils/
  package.json

scripts/
  setup_local.sh
  setup_ubuntu.sh
  start_backend.sh
  start_frontend.sh

docs/
  INSTALLATION.md
  ARCHITECTURE.md
  DATA_SOURCES.md
  API.md
  STRATEGY_ENGINE.md

---

# 16. API BACKEND

Criar endpoints REST organizados por domínio.

Exemplos:

GET /api/dashboard

GET /api/wallets

POST /api/wallets

GET /api/wallets/{id}

GET /api/wallets/{id}/trades

GET /api/wallets/{id}/positions

POST /api/wallets/{id}/historical-sync

GET /api/tokens/{address}

GET /api/tokens/{address}/snapshots

GET /api/tokens/{address}/indicators

GET /api/trades

GET /api/strategies

POST /api/strategies/analyze

GET /api/signals

GET /api/paper-trading/accounts

GET /api/paper-trading/trades

POST /api/backtests

GET /api/backtests/{id}

GET /api/providers/status

GET /api/settings

Criar documentação automática pelo Swagger/OpenAPI do FastAPI.

Criar autenticação para o painel, protegendo endpoints administrativos e configurações.

---

# 17. EXECUÇÃO LOCAL E UBUNTU

Não utilizar Docker, docker-compose ou dependência de containers.

O projeto deverá funcionar com:

- Python virtualenv.
- PostgreSQL instalado localmente.
- Redis opcional.
- Node.js e npm.
- Arquivos `.env`.

Criar scripts para:

1. Preparar ambiente.
2. Instalar dependências.
3. Configurar banco.
4. Executar migrations.
5. Iniciar backend.
6. Iniciar frontend.
7. Executar testes.
8. Verificar conectividade dos provedores.

Criar documentação específica para Ubuntu.

Preparar arquivos de serviço systemd para backend e workers.

Não armazenar chaves de API no código-fonte.

---

# 18. REQUISITOS DE CONFIABILIDADE

O sistema precisa ser tolerante a falhas.

Implementar:
- Logs estruturados.
- Retry com backoff.
- Controle de rate limit.
- Checkpoints.
- Idempotência.
- Deduplicação de eventos.
- Monitoramento de conexão.
- Reconexão automática.
- Fila de eventos.
- Tratamento de dados incompletos.
- Testes unitários.
- Testes de integração.
- Versionamento do parser.

Não permitir que uma falha de um provedor interrompa todo o sistema.

Não somar duas vezes a mesma operação.

Não considerar uma transação pendente como confirmada.

Registrar o horário de ocorrência do evento e o horário em que ele foi recebido pelo sistema. Isso permitirá medir atrasos reais.

---

# 19. SEGURANÇA E LIMITES DE OPERAÇÃO

Nesta versão, o sistema será exclusivamente de análise e paper trading.

Não implementar:
- Assinatura de transações.
- Compra ou venda real.
- Conexão com carteira privada.
- Armazenamento de seed phrase.
- Armazenamento de private keys.
- Execução automática de swaps.

Somente utilizar informações públicas e APIs autorizadas.

Não tentar inferir identidade pessoal de donos de wallets sem evidências públicas.

---

# 20. ORDEM OBRIGATÓRIA DE DESENVOLVIMENTO

Não desenvolver todas as funcionalidades de uma vez.

Trabalhar em fases, com entregas funcionais.

## ETAPA 0 — Fundação
- Criar estrutura.
- Configurar FastAPI.
- Configurar React.
- Configurar PostgreSQL.
- Criar migrations.
- Criar `.env.example`.
- Criar documentação.
- Criar dashboard inicial.
- Garantir execução local.

## ETAPA 1 — Wallet Intelligence
- Cadastrar as wallets iniciais.
- Consultar histórico.
- Sincronizar transações antigas.
- Monitorar novas transações.
- Interpretar swaps.
- Reconstruir posições.
- Calcular PnL.
- Criar painel de wallets e operações.

## ETAPA 2 — Market Intelligence
- Integrar Birdeye e DexScreener.
- Capturar preço, liquidez, volume e market cap.
- Calcular indicadores.
- Registrar snapshots.
- Relacionar snapshots com operações.
- Criar painel de tokens.

## ETAPA 3 — Strategy Discovery
- Analisar operações vencedoras e perdedoras.
- Criar estatísticas.
- Descobrir padrões.
- Comparar wallets.
- Criar painel de estratégias.

## ETAPA 4 — Cross-Wallet Intelligence
- Detectar tokens em comum.
- Identificar sequência de compras.
- Medir consenso.
- Registrar resultados posteriores.

## ETAPA 5 — Signal Engine
- Comparar mercado atual com padrões.
- Gerar sinais explicáveis.
- Registrar confiança e riscos.
- Criar alertas.

## ETAPA 6 — Paper Trading
- Criar capital virtual de US$100 por par.
- Simular operações.
- Calcular taxas e slippage.
- Testar atrasos.
- Criar painel de desempenho.

## ETAPA 7 — Backtesting
- Utilizar histórico real disponível.
- Reproduzir estratégias.
- Comparar resultados.
- Evitar lookahead bias.
- Gerar relatórios.

## ETAPA 8 — Expansão multichain
Depois de validar Solana, adicionar:
- Base.
- BNB Chain.
- Ethereum.
- Outras redes EVM.
- Outras redes com provedores adequados.

Criar adaptadores por blockchain, sem misturar a lógica específica de cada rede.

---

# 21. CRITÉRIOS DE ACEITAÇÃO

Uma fase só poderá ser considerada concluída quando:

1. O backend iniciar sem erros.
2. O frontend funcionar.
3. As migrations funcionarem.
4. Os dados reais forem persistidos.
5. Os endpoints estiverem documentados.
6. Os testes principais passarem.
7. A interface exibir os dados recebidos.
8. Erros de provedores forem registrados.
9. A documentação estiver atualizada.
10. Não existirem dados fictícios apresentados como reais.

Na primeira entrega, quero obrigatoriamente:

- Projeto criado e executável.
- Banco configurado.
- Cadastro das cinco wallets principais.
- Sincronização histórica funcionando para pelo menos uma wallet Solana.
- Monitoramento de novas transações.
- Reconstrução inicial de compras e vendas.
- Dashboard mostrando dados reais.
- Status de cada integração.

Se alguma API exigir chave, informar exatamente qual chave preciso configurar e onde.

Se uma fonte não oferecer determinado dado, não inventar uma alternativa silenciosa.

---

# 22. INSTRUÇÃO FINAL AO WINDSURF

Comece pela ETAPA 0 e ETAPA 1.

Antes de escrever código:
1. Analise o ambiente atual.
2. Verifique se já existem arquivos ou projetos.
3. Não sobrescreva funcionalidades existentes sem necessidade.
4. Apresente um plano curto dos arquivos que serão criados ou alterados.

Depois implemente a primeira etapa funcional.

Não avance automaticamente para todas as etapas. Ao concluir cada fase:
- Execute os testes.
- Corrija os erros.
- Atualize a documentação.
- Informe os arquivos criados.
- Informe os comandos para executar.
- Informe quais chaves de API são necessárias.
- Informe o que está realmente funcionando.
- Informe o que ainda está pendente.

Priorize código funcional, persistência real, rastreabilidade das operações e precisão dos cálculos.

O objetivo final é construir uma plataforma capaz de estudar traders on-chain, entender suas condições de entrada e saída, descobrir estratégias com evidência estatística e testar sua reprodução com capital virtual de US$100 por par.
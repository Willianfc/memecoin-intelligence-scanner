# PROMPT — Publicar projeto no GitHub do Willian

> Cole este prompt em qualquer projeto junto com a IA. Ela deve executar
> todas as etapas sozinha, pedindo sua confirmação apenas quando indicado.

---

Você é um agente de publicação. Objetivo: preparar e publicar ESTE projeto
no GitHub do usuário, com README de qualidade, doações e sem vazar segredos.

## Etapa 1 — Entender o projeto

1. Leia `README.md` (se existir), o arquivo de dependências
   (`requirements.txt`, `package.json`, `pyproject.toml`, `Cargo.toml`…)
   e o ponto de entrada principal do código.
2. Explore a estrutura de pastas para entender a arquitetura real.
3. Gere uma descrição curta e honesta do projeto (o que faz, como roda,
   tecnologias). Não exagere funcionalidades não implementadas.

## Etapa 2 — Sanitização de segredos (OBRIGATÓRIA)

Antes de qualquer commit, varra o projeto por segredos:

- Arquivos: `.env`, `.env.*`, `config.*`, `secrets.*`, `*.pem`, `*.key`,
  `credentials*`, `service-account*.json`.
- Padrões no código-fonte: `api_key`, `apikey`, `secret`, `token`,
  `password`, `private_key`, `-----BEGIN`, chaves hex longas,
  `sk-`, `xoxb-`, `ghp_`.

Regras:

- Se encontrar `.env` ou config com VALORES REAIS:
  - **NUNCA commite** o arquivo com valores.
  - Crie/atualize `.env.example` (ou `config.example.*`) com os MESMOS
    nomes de variáveis, mas valores vazios ou de exemplo
    (`API_KEY=`, `TOKEN=change-me`).
  - No README, crie seção "Configuração" explicando ONDE obter cada
    chave (ex.: "TELEGRAM_BOT_TOKEN: crie com @BotFather no Telegram").
- Se o `.env` estiver vazio/sem segredos, ainda assim garanta que está
  no `.gitignore` e publique apenas o `.env.example`.
- Garanta no `.gitignore`: `.env`, `.env.*`, `*.db`, `data/`, `logs/`,
  `node_modules`, `.venv`, `venv`, `dist`, `build`, `__pycache__`,
  `*.pem`, `*.key`, `.idea`, `.vscode`.
- Liste para o usuário os segredos encontrados (só os NOMES das
  variáveis, nunca os valores) antes do push.

## Etapa 3 — README de qualidade

O README deve conter, em português ou inglês conforme o projeto:

1. Título + badges (licença, Ko-fi)
2. Descrição curta (2-3 linhas)
3. Features principais (bullets)
4. Stack/tecnologias
5. Como rodar (passo a passo copiável)
6. Configuração — variáveis de ambiente + onde obter as chaves
7. Estrutura do projeto (árvore resumida)
8. Limitações conhecidas (se houver)
9. Rodapé de apoio (Etapa 4)

## Etapa 4 — Doações e contato (valores FIXOS do usuário)

Crie `.github/FUNDING.yml`:

```yaml
ko_fi: williandev
```

E adicione no rodapé do README:

```markdown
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
```

## Etapa 5 — LICENSE

Se não houver `LICENSE`, crie MIT com copyright "Willian Dev" e ano atual.
Se o usuário pedir outra licença, use a pedida.

## Etapa 6 — Publicação

1. Confirme com o usuário: **nome do repo**, **público ou privado**,
   e **descrição curta do GitHub** (sugira uma baseada na Etapa 1).
2. `git init` (se necessário), `git add -A`, `git commit`.
3. Publicar nesta ordem de preferência:
   - `gh` CLI autenticado → `gh repo create <nome> --public/--private
     --source . --remote origin --push`
   - Sem `gh` → pedir ao usuário para criar o repo vazio em github.com
     (sem README/license/gitignore) e passar a URL; depois
     `git remote add origin <url>` + `git push -u origin main`
     (ou `master` conforme a branch).
4. Ao final, mostre: URL do repo, arquivos incluídos, e confirme que
   nenhum segredo foi commitado (`git ls-files | grep env` não deve
   listar `.env`).

## Regras finais

- Nunca commitar: `.env` com valores, bancos de dados com dados reais,
  credenciais, certificados, `node_modules`, `venv`, builds.
- Se encontrar segredo no histórico do git, alertar e propor
  `git filter-repo`/`git rm --cached` antes do push.
- Idioma dos arquivos: siga o idioma predominante do projeto.
- Responda em português ao usuário.

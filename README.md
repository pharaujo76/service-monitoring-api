# Service Monitoring API

![CI](https://github.com/SEU_USUARIO/SEU_REPOSITORIO/actions/workflows/ci.yml/badge.svg)

API REST para monitoramento de servicos com foco em demonstrar praticas de DevSecOps de forma objetiva no portfolio.

## Resumo do projeto

Esta API simula um componente real de operacao: servicos registram estado (`healthy`, `degraded`, `down`), a aplicacao armazena historico, calcula uptime e disponibiliza visibilidade operacional.

O objetivo nao e apenas entregar CRUD, e sim mostrar uma entrega completa com seguranca, observabilidade, automacao e execucao em container.

## Por que essas ferramentas

- FastAPI: produtividade alta para API REST, validacao de dados com Pydantic e documentacao Swagger nativa em `/docs`.
- SQLite: persistencia simples para demonstracao rapida, sem overhead de infraestrutura.
- Prometheus: exposicao de metricas tecnicas em `/metrics` e coleta real via um servidor Prometheus no `docker-compose`.
- Docker e Docker Compose: padronizam ambiente e facilitam reproducao local.
- GitHub Actions e Azure Pipelines: dois pipelines de CI equivalentes, validando qualidade e seguranca a cada push.
- Bandit e pip-audit: cobrem SAST e vulnerabilidades de dependencia no pipeline.

## Funcionalidades

- Cadastro e consulta de servicos monitorados (`POST/GET /services`, `GET /services/{id}`).
- Registro de heartbeat com status e latencia.
- Consulta de uptime por janela de tempo.
- Listagem de incidentes abertos (servicos em `down` ou `degraded`).
- Endpoints de operacao: `/health`, `/ready`, `/metrics`.
- Protecao de endpoints de escrita via `X-API-Key` (comparacao em tempo constante).
- Coleta de metricas via Prometheus real, incluso no `docker-compose`.

## Subir rapido com Docker

1. Copie o arquivo de ambiente.

```powershell
Copy-Item .env.example .env
```

2. Inicie os containers (API + Prometheus).

```powershell
docker compose up --build
```

3. Valide os endpoints.

- Docs (Swagger): http://localhost:8000/docs
- Health: http://localhost:8000/health
- Ready: http://localhost:8000/ready
- Metrics (Prometheus format): http://localhost:8000/metrics
- Prometheus UI (metricas ja sendo coletadas): http://localhost:9090

No Prometheus UI, va em "Status > Targets" para ver o target `monitoring-api` como `UP`, ou rode uma query como `http_requests_total` em "Graph".

## Rodar local sem Docker

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Rodar os testes

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
```

Os testes usam um banco SQLite separado (`data/test_monitoring.db`, via variavel `DATABASE_PATH`) e uma API key de teste, entao nao tocam no banco de desenvolvimento.

## Checklist de teste rapido (manual)

1. API responde `200` em `GET /health`.
2. API responde `200` em `GET /ready`.
3. `GET /metrics` retorna conteudo Prometheus.
4. `POST /services` sem `X-API-Key` retorna `401`.
5. `POST /services` com `X-API-Key` cria um servico.
6. `GET /services` lista os servicos criados.
7. `GET /services/{id}` retorna um servico especifico (404 se nao existir).
8. `POST /services/{id}/heartbeat` com status `healthy` grava evento.
9. `GET /services/{id}/uptime?minutes=60` retorna percentual de uptime.
10. `GET /incidents/open` lista servicos com ultimo status `down` ou `degraded`.
11. `pytest -q` executa com sucesso (17 testes).
12. `docker compose up --build` sobe API + Prometheus sem falhas.

## Exemplos de chamadas

Criar servico:

```powershell
$headers = @{ "X-API-Key" = "troque-essa-chave" }
$body = @{ name = "auth-api"; base_url = "https://example.local" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/services" -Headers $headers -ContentType "application/json" -Body $body
```

Listar servicos:

```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/services"
```

Enviar heartbeat:

```powershell
$headers = @{ "X-API-Key" = "troque-essa-chave" }
$body = @{ status = "healthy"; latency_ms = 24 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/services/1/heartbeat" -Headers $headers -ContentType "application/json" -Body $body
```

Consultar uptime:

```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/services/1/uptime?minutes=60"
```

## CI e seguranca

Dois pipelines equivalentes, cada um executando:

- testes automatizados com `pytest`
- analise estatica de seguranca com `bandit`
- auditoria de dependencias com `pip-audit`
- build da imagem Docker

Onde rodam:

- `.github/workflows/ci.yml`: GitHub Actions (roda automaticamente ao dar push no GitHub, sem configuracao extra).
- `azure-pipelines.yml`: Azure Pipelines (requer conectar o repositorio a um projeto no Azure DevOps).

## Estrutura

- `app/main.py`: endpoints, observabilidade e regras de API.
- `app/db.py`: inicializacao e acesso ao banco.
- `app/security.py`: autenticacao por API key.
- `tests/`: suite com testes de health, servicos, heartbeat/uptime e incidentes.
- `.github/workflows/ci.yml`: CI no GitHub Actions.
- `azure-pipelines.yml`: CI no Azure Pipelines.
- `prometheus.yml`: configuracao de scrape do Prometheus.

## Como publicar isso no portfolio

Sim, da para publicar — e o jeito mais simples e so deixar o codigo publico no GitHub, sem precisar hospedar a API rodando 24/7. Passo a passo:

1. **Suba o repositorio no GitHub como publico.**

   ```powershell
   git init
   git add .
   git commit -m "Service Monitoring API: FastAPI, Docker, CI, observabilidade"
   git branch -M main
   git remote add origin https://github.com/SEU_USUARIO/monitoring-api.git
   git push -u origin main
   ```

   Depois de criar o repositorio, atualize o badge no topo deste README trocando `SEU_USUARIO/SEU_REPOSITORIO` pelo caminho real — o badge do GitHub Actions vai mostrar "passing" direto na pagina do repositorio, sem o visitante precisar logar em nada.

2. **Deixe o repositorio "auto-explicavel".** O README ja cobre: o que o projeto faz, como rodar, como testar, o que o CI valida. Isso e o suficiente para alguem clonar e rodar em minutos.

3. **Nao precisa de deploy publico para provar que funciona.** Um link de repositorio com CI verde, testes passando e Docker funcional ja demonstra a competencia. Se quiser ir alem, opcoes de deploy gratuito para deixar a API acessivel via URL publica: Railway, Render (free tier) ou Fly.io. Nesse caso, troque a `API_KEY` padrao antes de publicar de verdade.

4. **No LinkedIn/currículo, use o texto pronto em [PORTFOLIO_TEXT.md](PORTFOLIO_TEXT.md).** Ja tem versao curta (para a descricao do repo), media (para o post/README de portfolio) e uma fala de 30-40s para entrevista.

5. **Se for falar disso em entrevista, tenha na ponta da lingua:**
   - Por que SQLite e nao Postgres (demo simples, sem infra extra) e o que mudaria em producao (Postgres + migrations com Alembic).
   - Por que `X-API-Key` e nao JWT/OAuth (escopo pequeno e objetivo; JWT seria proximo passo natural).
   - Como o Prometheus consome o `/metrics` (scrape config em `prometheus.yml`, visivel no `docker-compose`).
   - O que o pipeline de CI barra: testes falhando, vulnerabilidade critica (`pip-audit`) ou problema de seguranca no codigo (`bandit`).

## Ideias para evoluir (proximos passos, se quiser continuar)

- Adicionar Grafana ao `docker-compose` com um dashboard provisionado lendo do Prometheus (visual bonito para print de portfolio).
- Trocar SQLite por Postgres + Alembic para simular ambiente mais proximo de producao.
- Adicionar rate limiting nos endpoints de escrita.
- Adicionar autenticacao mais robusta (JWT) como alternativa ao `X-API-Key`.
- Publicar a imagem Docker no GitHub Container Registry a partir do pipeline de CI.
- Deploy real em Railway/Render/Fly.io com URL publica no README.

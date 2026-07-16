# Service Monitoring API

API REST para monitoramento de servicos com foco em demonstrar praticas de DevSecOps de forma objetiva.

## Resumo do projeto

Esta API simula um componente real de operacao: servicos registram estado (`healthy`, `degraded`, `down`), a aplicacao armazena historico, calcula uptime e disponibiliza visibilidade operacional.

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

## Ideias para evoluir a API:

- Adicionar Grafana ao `docker-compose` com um dashboard provisionado lendo do Prometheus.
- Trocar SQLite por Postgres + Alembic para simular ambiente mais proximo de producao.
- Adicionar rate limiting nos endpoints de escrita.
- Adicionar autenticacao mais robusta (JWT) como alternativa ao `X-API-Key`.
- Publicar a imagem Docker no GitHub Container Registry a partir do pipeline de CI.
- Deploy real em Railway/Render/Fly.io com URL publica no README.

from dotenv import load_dotenv

load_dotenv()  # precisa rodar antes de importar app.security/app.db, que leem env vars no import

import json
import logging
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from app.db import get_conn, init_db
from app.schemas import (
    HeartbeatIn,
    HeartbeatOut,
    IncidentOut,
    ServiceCreate,
    ServiceOut,
    UptimeOut,
)
from app.security import require_api_key


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        return json.dumps(payload, ensure_ascii=True)


logger = logging.getLogger("monitoring-api")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("API started")
    yield


tags_metadata = [
    {
        "name": "Operacional",
        "description": "Endpoints de saude e observabilidade da propria API (health check, readiness e metricas Prometheus).",
    },
    {
        "name": "Servicos",
        "description": "Cadastro e consulta dos servicos monitorados.",
    },
    {
        "name": "Heartbeats",
        "description": "Registro de heartbeats (status + latencia) enviados pelos servicos monitorados.",
    },
    {
        "name": "Incidentes",
        "description": "Visibilidade operacional: uptime por servico e lista de incidentes abertos.",
    },
]

app = FastAPI(
    title="Service Monitoring API",
    description=(
        "API de monitoramento de servicos: recebe heartbeats, calcula uptime "
        "e expoe incidentes abertos e metricas Prometheus.\n\n"
        "Endpoints de escrita (`POST`) exigem o header `X-API-Key`."
    ),
    version="1.0.0",
    contact={"name": "Pedro Lima"},
    license_info={"name": "MIT"},
    openapi_tags=tags_metadata,
    lifespan=lifespan,
)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["path", "method"])
HEARTBEAT_COUNT = Counter("heartbeats_total", "Total heartbeats", ["status"])
HEARTBEAT_LATENCY = Histogram(
    "heartbeat_latency_ms",
    "Latency reported by monitored service in ms",
    buckets=(5, 10, 20, 50, 100, 200, 500, 1000, 3000),
)


@app.middleware("http")
async def metrics_middleware(request, call_next):
    REQUEST_COUNT.labels(path=request.url.path, method=request.method).inc()
    response = await call_next(request)
    return response


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["Operacional"], summary="Liveness check")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready", tags=["Operacional"], summary="Readiness check (banco de dados)")
def ready() -> dict:
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
        return {"status": "ready"}
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")


@app.get("/metrics", tags=["Operacional"], summary="Metricas no formato Prometheus")
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post(
    "/services",
    response_model=ServiceOut,
    dependencies=[Depends(require_api_key)],
    tags=["Servicos"],
    summary="Cadastrar servico monitorado",
)
def create_service(payload: ServiceCreate) -> ServiceOut:
    now = datetime.now(timezone.utc)
    with get_conn() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO services(name, base_url, created_at) VALUES(?, ?, ?)",
                (payload.name, payload.base_url, now.isoformat()),
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="service already exists")

        row = conn.execute("SELECT * FROM services WHERE id = ?", (cur.lastrowid,)).fetchone()

    logger.info("service_created name=%s", payload.name)
    return ServiceOut(
        id=row["id"],
        name=row["name"],
        base_url=row["base_url"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


@app.get(
    "/services",
    response_model=list[ServiceOut],
    tags=["Servicos"],
    summary="Listar servicos monitorados",
)
def list_services() -> list[ServiceOut]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM services ORDER BY id").fetchall()

    return [
        ServiceOut(
            id=row["id"],
            name=row["name"],
            base_url=row["base_url"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
        for row in rows
    ]


@app.get(
    "/services/{service_id}",
    response_model=ServiceOut,
    tags=["Servicos"],
    summary="Consultar um servico especifico",
)
def get_service(service_id: int) -> ServiceOut:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM services WHERE id = ?", (service_id,)).fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="service not found")

    return ServiceOut(
        id=row["id"],
        name=row["name"],
        base_url=row["base_url"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


@app.post(
    "/services/{service_id}/heartbeat",
    response_model=HeartbeatOut,
    dependencies=[Depends(require_api_key)],
    tags=["Heartbeats"],
    summary="Registrar heartbeat de um servico",
)
def heartbeat(service_id: int, payload: HeartbeatIn) -> HeartbeatOut:
    now = datetime.now(timezone.utc)
    with get_conn() as conn:
        exists = conn.execute("SELECT id FROM services WHERE id = ?", (service_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="service not found")

        cur = conn.execute(
            """
            INSERT INTO heartbeats(service_id, status, latency_ms, checked_at)
            VALUES(?, ?, ?, ?)
            """,
            (service_id, payload.status.value, payload.latency_ms, now.isoformat()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM heartbeats WHERE id = ?", (cur.lastrowid,)).fetchone()

    HEARTBEAT_COUNT.labels(status=payload.status.value).inc()
    if payload.latency_ms is not None:
        HEARTBEAT_LATENCY.observe(payload.latency_ms)

    logger.info("heartbeat service_id=%s status=%s", service_id, payload.status.value)

    return HeartbeatOut(
        id=row["id"],
        service_id=row["service_id"],
        status=row["status"],
        latency_ms=row["latency_ms"],
        checked_at=datetime.fromisoformat(row["checked_at"]),
    )


@app.get(
    "/services/{service_id}/uptime",
    response_model=UptimeOut,
    tags=["Incidentes"],
    summary="Calcular uptime de um servico numa janela de tempo",
)
def service_uptime(service_id: int, minutes: int = 60) -> UptimeOut:
    if minutes <= 0 or minutes > 43200:
        raise HTTPException(status_code=400, detail="minutes out of range")

    start = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT status FROM heartbeats
            WHERE service_id = ? AND checked_at >= ?
            """,
            (service_id, start.isoformat()),
        ).fetchall()

    total = len(rows)
    healthy = sum(1 for r in rows if r["status"] == "healthy")
    uptime = (healthy / total * 100.0) if total > 0 else 0.0

    return UptimeOut(
        service_id=service_id,
        window_minutes=minutes,
        total_checks=total,
        healthy_checks=healthy,
        uptime_percent=round(uptime, 2),
    )


@app.get(
    "/incidents/open",
    response_model=list[IncidentOut],
    tags=["Incidentes"],
    summary="Listar servicos com incidente aberto (down ou degraded)",
)
def open_incidents() -> list[IncidentOut]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            WITH last_status AS (
                SELECT h.service_id, h.status, h.checked_at
                FROM heartbeats h
                JOIN (
                    SELECT service_id, MAX(checked_at) AS max_checked
                    FROM heartbeats
                    GROUP BY service_id
                ) mx
                ON h.service_id = mx.service_id AND h.checked_at = mx.max_checked
            )
            SELECT s.id AS service_id, s.name, ls.status, ls.checked_at
            FROM services s
            JOIN last_status ls ON ls.service_id = s.id
            WHERE ls.status IN ('down', 'degraded')
            ORDER BY ls.checked_at DESC
            """
        ).fetchall()

    return [
        IncidentOut(
            service_id=row["service_id"],
            name=row["name"],
            last_status=row["status"],
            last_checked_at=datetime.fromisoformat(row["checked_at"]),
        )
        for row in rows
    ]

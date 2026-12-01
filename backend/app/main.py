import os
import secrets
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest
from pydantic import BaseModel, Field 
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from .db import Base, engine, get_db 
from .models import Metric

API_KEY = os.getenv('API_KEY', 'change-me')

CPU = Gauge('fleet_cpu_percent', 'CPU usage percent', ['host'])
RAM = Gauge('fleet_ram_percent', 'RAM usage percent', ['host'])
DISK = Gauge('fleet_disk_percent', 'Disk usage percent', ['host'])
LAST_SEEN = Gauge('fleet_last_seen_timestamp_seconds', 'Unix time of last reading', ['host'])
INGESTED = Counter('fleet_ingest', 'Readings recieved', ['host'])

@asynccontextmanager
async def lifespan (app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title='FleetWatch API', lifespan=lifespan)


class MetricIn(BaseModel):
   host: str =  Field(min_length=1, max_length=100) 
   cpu: float = Field(ge=0, le=100)
   ram: float = Field(ge=0, le=100)
   disk: float = Field(ge=0, le=100)

def require_key(x_api_key: str = Header(default='')):
    if not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401,
detail='Invalid API key')

def row_to_dict(r: Metric):
    return {
        'host': r.host,
        'cpu': r.cpu,
        'ram': r.ram,
        'disk': r.disk,
        'time': r.created_at,
    } 

@app.get('/health')
def health():
    return {'status':'ok'}

@app.post('/ingest', status_code=201, dependencies=[Depends(require_key)])
def ingest(m: MetricIn, db: Session= Depends(get_db)):
    db.add(Metric(**m.model_dump()))
    db.commit()
    CPU.labels(m.host).set(m.cpu)
    RAM.labels(m.host).set(m.ram)
    DISK.labels(m.host).set(m.disk)
    LAST_SEEN.labels(m.host).set(time.time())
    INGESTED.labels(m.host).inc()
    return {'saved':True}

@app.get('/hosts')
def hosts(db: Session = Depends(get_db)):
    latest = select(func.max(Metric.id).label('mid')).group_by(Metric.host).subquery()
    rows = db.execute(
        select(Metric).join(latest, Metric.id == latest.c.mid).order_by(Metric.host)).scalars()
    return [
        row_to_dict(r) for r in rows
    ]

@app.get('/hosts/{host}/metrics')
def history(host: str, limit: int=50, db: Session = Depends(get_db)):
    limit = max(1, min(limit, 500))
    rows = (
        db.execute(
            select(Metric)
            .where(Metric.host == host)
            .order_by(Metric.id.desc())
            .limit(limit)
        )
        .scalars()
        .all()
    )
    if not rows:
        raise HTTPException(status_code=404, detail='Host not found')
    return [row_to_dict(r) for r in rows]

@app.get('/metrics', include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

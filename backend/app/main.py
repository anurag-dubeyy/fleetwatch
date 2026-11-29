import os
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field 
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from .db import Base, engine, get_db 
from .models import Metric

API_KEY = os.getenv('API_KEY', 'change-me')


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

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.post('/ingest', status_code=201, dependencies=[Depends(require_key)])
def ingest(m: MetricIn, db: Session= Depends(get_db)):
    db.add(Metric(**m.model_dump()))
    db.commit()
    return {'saved':True}

@app.get('/hosts')
def hosts(db: Session = Depends(get_db)):
    latest = select(func.max(Metric.id).label('mid')).group_by(Metric.host).subquery()
    rows = db.execute(
        select(Metric).join(latest, Metric.id == latest.c.mid).order_by(Metric.host)).scalars().all()
    return [
        {
            'host': row.host,
            'cpu': row.cpu,
            'ram': row.ram,
            'disk': row.disk
        }
        for row in rows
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
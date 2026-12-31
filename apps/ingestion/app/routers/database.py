from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..gateway import gw
from ..services.structured_compile import ingest_catalog, compile_source, metrics_from_sql

router = APIRouter(prefix='/api/v1/database', tags=['database'])


class SourceBody(BaseModel):
    source_id: str


@router.post('/ingest')
def ingest(body: SourceBody, db: Session = Depends(get_db)):
    try:
        stats = ingest_catalog(db, body.source_id)
        db.commit()
        return stats
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))


@router.post('/compile')
def compile(body: SourceBody, db: Session = Depends(get_db)):
    try:
        stats = compile_source(db, gw, body.source_id)
        db.commit()
        return stats
    except Exception as e:
        db.rollback()
        raise HTTPException(500, str(e))


class MetricsBody(BaseModel):
    source_id: str
    queries: list[str]


@router.post('/metrics')
def metrics(body: MetricsBody, db: Session = Depends(get_db)):
    try:
        stats = metrics_from_sql(db, gw, body.source_id, body.queries)
        db.commit()
        return stats
    except Exception as e:
        db.rollback()
        raise HTTPException(500, str(e))

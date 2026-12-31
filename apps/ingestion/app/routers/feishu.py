from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..db import get_db
from ..gateway import gw
from ..services.feishu_sync import sync_source, preview_files

router = APIRouter(prefix='/api/v1/feishu', tags=['feishu'])


class SyncBody(BaseModel):
    source_id: str


@router.post('/sync')
def sync(body: SyncBody, db: Session = Depends(get_db)):
    try:
        return sync_source(db, gw, body.source_id)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get('/files')
def files(source_id: str, db: Session = Depends(get_db)):
    try:
        return preview_files(db, source_id)
    except Exception as e:
        raise HTTPException(400, str(e))

from fastapi import APIRouter
from sqlalchemy import text
from ..db import engine

router = APIRouter(tags=['health'])


@router.get('/health')
def health():
    db_ok = True
    try:
        with engine.connect() as c:
            c.execute(text('SELECT 1'))
    except Exception:
        db_ok = False
    return {'status': 'ok' if db_ok else 'degraded', 'service': 'core-api', 'db': db_ok}

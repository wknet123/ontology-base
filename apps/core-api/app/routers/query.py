from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import select, or_
from ontology_metamodel import Source, SemanticRule
from model_gateway import ModelGateway
from ..db import get_db
from ..auth import require_token
from ..services.data_query import build_context, generate_sql, execute_sql

router = APIRouter(prefix='/api/v1/query', tags=['query'], dependencies=[Depends(require_token)])
_gw = ModelGateway()


class QueryBody(BaseModel):
    question: str
    source_id: str


@router.post('')
def query(body: QueryBody, db: Session = Depends(get_db)):
    source = db.get(Source, body.source_id)
    if not source or source.kind != 'database':
        raise HTTPException(400, 'database source required')
    ctx = build_context(db, source)
    rules = db.scalars(select(SemanticRule).where(SemanticRule.enabled == True, or_(SemanticRule.domain_id == source.domain_id, SemanticRule.domain_id.is_(None)))).all()
    rules_text = '\n'.join(f'- [{r.category}] {r.rule_text}' for r in rules)
    sql, expl = generate_sql(_gw, body.question, ctx, rules_text)
    if not sql:
        raise HTTPException(400, 'no SQL generated')
    err = None
    for attempt in range(2):
        try:
            cols, rows = execute_sql(source.config['url'], sql)
            return {'ok': True, 'question': body.question, 'sql': sql, 'explanation': expl, 'columns': cols, 'rows': rows, 'row_count': len(rows)}
        except Exception as e:
            err = str(e)[:300]
            if attempt == 0:
                sql, expl = generate_sql(_gw, body.question, ctx, rules_text, error=err)
                if not sql:
                    break
    return {'ok': False, 'question': body.question, 'sql': sql, 'error': err}

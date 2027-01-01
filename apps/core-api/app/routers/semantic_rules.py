from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from ontology_metamodel import SemanticRule, Domain
from ..db import get_db
from ..auth import require_token

router = APIRouter(prefix='/api/v1/semantic-rules', tags=['semantic-rules'], dependencies=[Depends(require_token)])


class RuleBody(BaseModel):
    domain_id: str | None = None
    name: str
    category: str = 'general'
    rule_text: str
    enabled: bool = True


class RuleUpdate(BaseModel):
    domain_id: str | None = None
    name: str | None = None
    category: str | None = None
    rule_text: str | None = None
    enabled: bool | None = None


@router.get('')
def list_rules(domain_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(SemanticRule)
    if domain_id:
        stmt = stmt.where(or_(SemanticRule.domain_id == domain_id, SemanticRule.domain_id.is_(None)))
    rows = db.scalars(stmt.order_by(SemanticRule.category, SemanticRule.name)).all()
    return [{'id': r.id, 'domain_id': r.domain_id, 'name': r.name, 'category': r.category, 'rule_text': r.rule_text, 'enabled': r.enabled} for r in rows]


@router.post('')
def create_rule(body: RuleBody, db: Session = Depends(get_db)):
    if body.domain_id and not db.get(Domain, body.domain_id):
        raise HTTPException(404, 'domain not found')
    r = SemanticRule(**body.model_dump())
    db.add(r); db.commit(); db.refresh(r)
    return {'id': r.id, 'name': r.name}


@router.put('/{rule_id}')
def update_rule(rule_id: str, body: RuleUpdate, db: Session = Depends(get_db)):
    r = db.get(SemanticRule, rule_id)
    if not r:
        raise HTTPException(404, 'rule not found')
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(r, k, v)
    db.commit()
    return {'id': r.id}


@router.delete('/{rule_id}')
def delete_rule(rule_id: str, db: Session = Depends(get_db)):
    r = db.get(SemanticRule, rule_id)
    if not r:
        raise HTTPException(404, 'rule not found')
    db.delete(r); db.commit()
    return {'deleted': rule_id}

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from ontology_metamodel import Instance, Evidence, InstanceRelation, Concept
from ..db import get_db
from ..gateway import gw
from ..services.resolution import consolidate, DEFAULT_THRESHOLD

router = APIRouter(prefix='/api/v1/instances', tags=['instances'])


class ResolveBody(BaseModel):
    concept_id: str | None = None
    domain_id: str | None = None
    threshold: float = DEFAULT_THRESHOLD


@router.post('/resolve')
def resolve(body: ResolveBody, db: Session = Depends(get_db)):
    stats = consolidate(db, gw, concept_id=body.concept_id, domain_id=body.domain_id, threshold=body.threshold)
    db.commit()
    return stats


@router.get('')
def list_instances(concept_id: str | None = None, domain_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Instance)
    if concept_id:
        stmt = stmt.where(Instance.concept_id == concept_id)
    if domain_id:
        stmt = stmt.where(Instance.concept_id.in_(select(Concept.id).where(Concept.domain_id == domain_id)))
    rows = db.scalars(stmt.order_by(Instance.created_at.desc()).limit(200)).all()
    return [{'id': i.id, 'concept_id': i.concept_id, 'natural_key': i.natural_key, 'attrs': i.attrs, 'confidence': i.confidence} for i in rows]


@router.get('/{inst_id}')
def get_instance(inst_id: str, db: Session = Depends(get_db)):
    i = db.get(Instance, inst_id)
    if not i:
        raise HTTPException(404, 'instance not found')
    ev = db.scalars(select(Evidence).where(Evidence.instance_id == inst_id)).all()
    rels = db.scalars(select(InstanceRelation).where(or_(InstanceRelation.from_instance == inst_id, InstanceRelation.to_instance == inst_id))).all()
    c = db.get(Concept, i.concept_id)
    return {'instance': {'id': i.id, 'natural_key': i.natural_key, 'attrs': i.attrs, 'confidence': i.confidence},
            'concept': c.name if c else None,
            'evidence': [{'attr': e.attr_name, 'chunk_id': e.chunk_id, 'span': [e.span_start, e.span_end], 'score': e.score} for e in ev],
            'relations': [{'kind': r.kind, 'from': r.from_instance, 'to': r.to_instance, 'confidence': r.confidence} for r in rels]}

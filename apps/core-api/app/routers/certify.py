from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Concept, Instance, Certification
from ..db import get_db
from ..auth import require_token

router = APIRouter(prefix='/api/v1', tags=['governance'], dependencies=[Depends(require_token)])


class CertifyBody(BaseModel):
    subject_type: str
    subject_id: str
    state: str  # draft / reviewed / certified / deprecated
    actor: str = ''
    note: str = ''


@router.post('/certify')
def certify(body: CertifyBody, db: Session = Depends(get_db)):
    if body.subject_type != 'concept':
        raise HTTPException(400, 'M1.7 supports concept certification only')
    o = db.get(Concept, body.subject_id)
    if not o:
        raise HTTPException(404, 'concept not found')
    o.cert_state = body.state
    db.add(Certification(subject_type=body.subject_type, subject_id=body.subject_id, state=body.state, actor=body.actor, note=body.note))
    db.commit()
    return {'subject_id': body.subject_id, 'state': body.state}


class RevokeBody(BaseModel):
    subject_type: str
    subject_id: str
    actor: str = ''
    note: str = ''


@router.post('/revoke')
def revoke(body: RevokeBody, db: Session = Depends(get_db)):
    if body.subject_type != 'concept':
        raise HTTPException(400, 'M1.7 supports concept certification only')
    o = db.get(Concept, body.subject_id)
    if not o:
        raise HTTPException(404, 'concept not found')
    prev = o.cert_state
    o.cert_state = 'draft'
    db.add(Certification(subject_type='concept', subject_id=body.subject_id, state='draft', actor=body.actor, note=f'revoke from {prev}: {body.note}'))
    db.commit()
    return {'subject_id': body.subject_id, 'previous': prev, 'state': 'draft'}


@router.get('/review-queue')
def review_queue(threshold: float = 0.8, db: Session = Depends(get_db)):
    concepts = db.scalars(select(Concept).where(Concept.cert_state == 'draft').limit(100)).all()
    instances = db.scalars(select(Instance).where(Instance.confidence < threshold).order_by(Instance.confidence).limit(100)).all()
    return {'concepts': [{'id': c.id, 'name': c.name, 'domain_id': c.domain_id, 'gen_status': c.gen_status} for c in concepts],
            'instances': [{'id': i.id, 'natural_key': i.natural_key, 'concept_id': i.concept_id, 'confidence': i.confidence} for i in instances]}

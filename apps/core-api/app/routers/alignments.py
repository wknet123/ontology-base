from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from ontology_metamodel import Alignment, Concept
from model_gateway import ModelGateway
from ..db import get_db
from ..auth import require_token
from ..services.alignment import discover

router = APIRouter(prefix='/api/v1/alignments', tags=['alignments'], dependencies=[Depends(require_token)])
_gw = ModelGateway()


class DiscoverBody(BaseModel):
    domains: list[str] = []
    threshold: float = 0.2
    max_pairs: int = 40


class CreateBody(BaseModel):
    left_concept: str
    right_concept: str
    kind: str = 'equivalent'
    confidence: float = 0.8
    basis: str = ''


class CertifyBody(BaseModel):
    state: str


@router.get('')
def list_alignments(db: Session = Depends(get_db)):
    rows = db.scalars(select(Alignment)).all()
    cmap = {c.id: c.name for c in db.scalars(select(Concept)).all()}
    return [{'id': a.id, 'left': cmap.get(a.left_concept), 'right': cmap.get(a.right_concept), 'kind': a.kind, 'confidence': a.confidence, 'basis': a.basis, 'cert_state': a.cert_state} for a in rows]


@router.post('/discover')
def discover_alignments(body: DiscoverBody, db: Session = Depends(get_db)):
    stats = discover(db, _gw, domains=body.domains or None, threshold=body.threshold, max_pairs=body.max_pairs)
    db.commit()
    return stats


@router.post('')
def create_alignment(body: CreateBody, db: Session = Depends(get_db)):
    if not db.get(Concept, body.left_concept) or not db.get(Concept, body.right_concept):
        raise HTTPException(404, 'concept not found')
    al = Alignment(left_concept=body.left_concept, right_concept=body.right_concept, kind=body.kind, confidence=body.confidence, basis=body.basis, cert_state='reviewed')
    db.add(al); db.commit()
    return {'id': al.id, 'kind': al.kind}


@router.delete('/{alignment_id}')
def delete_alignment(alignment_id: str, db: Session = Depends(get_db)):
    al = db.get(Alignment, alignment_id)
    if not al:
        raise HTTPException(404, 'alignment not found')
    db.delete(al); db.commit()
    return {'deleted': alignment_id}


@router.post('/{alignment_id}/certify')
def certify_alignment(alignment_id: str, body: CertifyBody, db: Session = Depends(get_db)):
    al = db.get(Alignment, alignment_id)
    if not al:
        raise HTTPException(404, 'alignment not found')
    al.cert_state = body.state
    db.commit()
    return {'id': al.id, 'cert_state': al.cert_state}


@router.post('/{alignment_id}/revoke')
def revoke_alignment(alignment_id: str, db: Session = Depends(get_db)):
    al = db.get(Alignment, alignment_id)
    if not al:
        raise HTTPException(404, 'alignment not found')
    prev = al.cert_state
    al.cert_state = 'draft'
    db.commit()
    return {'id': al.id, 'previous': prev, 'cert_state': 'draft'}

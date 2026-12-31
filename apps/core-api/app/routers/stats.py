from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ontology_metamodel import (Domain, Source, Concept, Attribute, Relationship, Metric,
                                Instance, Alignment, Document, Chunk)
from ..db import get_db
from ..auth import require_token

router = APIRouter(prefix='/api/v1/stats', tags=['stats'], dependencies=[Depends(require_token)])


@router.get('/summary')
def summary(db: Session = Depends(get_db)):
    def count(model):
        return db.scalar(select(func.count()).select_from(model)) or 0
    domains = db.scalars(select(Domain)).all()
    by_domain = []
    for d in domains:
        n = db.scalar(select(func.count()).select_from(Concept).where(Concept.domain_id == d.id)) or 0
        by_domain.append({'domain': d.name, 'display_name': d.display_name, 'concepts': n})
    sources = db.scalars(select(Source)).all()
    by_kind: dict = {}
    for s in sources:
        by_kind[s.kind] = by_kind.get(s.kind, 0) + 1
    total = count(Concept)
    certified = db.scalar(select(func.count()).select_from(Concept).where(Concept.cert_state == 'certified')) or 0
    return {
        'counts': {'domains': len(domains), 'sources': len(sources), 'concepts': total,
                   'attributes': count(Attribute), 'relationships': count(Relationship),
                   'metrics': count(Metric), 'instances': count(Instance), 'alignments': count(Alignment),
                   'documents': count(Document), 'chunks': count(Chunk)},
        'by_domain': by_domain,
        'sources_by_kind': by_kind,
        'cert_coverage': (certified / total) if total else 0.0,
    }

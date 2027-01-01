from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from ontology_metamodel import Domain, Concept, Attribute, Relationship, Metric
from ..db import get_db
from ..auth import require_token
from ..schemas import ConceptCreate, ConceptRead
from ..services.references import concept_refs

router = APIRouter(prefix='/api/v1/concepts', tags=['concepts'], dependencies=[Depends(require_token)])


@router.get('', response_model=list[ConceptRead])
def list_concepts(domain_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Concept)
    if domain_id:
        stmt = stmt.where(Concept.domain_id == domain_id)
    return db.scalars(stmt.order_by(Concept.name)).all()


@router.post('', response_model=ConceptRead, status_code=201)
def create_concept(body: ConceptCreate, db: Session = Depends(get_db)):
    if not db.get(Domain, body.domain_id):
        raise HTTPException(404, 'domain not found')
    c = Concept(**body.model_dump())
    db.add(c); db.commit(); db.refresh(c)
    return c


@router.get('/{concept_id}/references')
def concept_references(concept_id: str, db: Session = Depends(get_db)):
    if not db.get(Concept, concept_id):
        raise HTTPException(404, 'concept not found')
    return concept_refs(db, concept_id)


@router.delete('/{concept_id}')
def delete_concept(concept_id: str, force: bool = False, db: Session = Depends(get_db)):
    c = db.get(Concept, concept_id)
    if not c:
        raise HTTPException(404, 'concept not found')
    refs = concept_refs(db, concept_id)
    if refs['total'] > 0 and not force:
        raise HTTPException(409, detail={'message': '概念被引用，需 force=true 强制删除', 'references': refs})
    db.delete(c); db.commit()
    return {'deleted': concept_id, 'forced': force, 'references': refs}


@router.get('/{concept_id}')
def get_concept(concept_id: str, db: Session = Depends(get_db)):
    c = db.get(Concept, concept_id)
    if not c:
        raise HTTPException(404, 'concept not found')
    attrs = db.scalars(select(Attribute).where(Attribute.concept_id == concept_id)).all()
    rels = db.scalars(select(Relationship).where(or_(Relationship.from_concept == concept_id, Relationship.to_concept == concept_id))).all()
    metrics = db.scalars(select(Metric).where(Metric.concept_id == concept_id)).all()
    dom = db.get(Domain, c.domain_id)
    return {
        'concept': ConceptRead.model_validate(c).model_dump(),
        'domain_name': dom.name if dom else None,
        'attributes': [{'id': a.id, 'name': a.name, 'dtype': a.dtype, 'description': a.description} for a in attrs],
        'relationships': [{'id': r.id, 'from': r.from_concept, 'to': r.to_concept, 'kind': r.kind, 'description': r.description, 'validated': r.validated} for r in rels],
        'metrics': [{'id': m.id, 'name': m.name, 'description': m.description, 'sql_text': m.sql_text} for m in metrics],
    }

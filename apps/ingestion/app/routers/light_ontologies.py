from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import LightOntology, Domain
from ..db import get_db
from ..services.ontology_store import save_light_ontology

router = APIRouter(prefix='/api/v1/light-ontologies', tags=['light-ontologies'])


class SaveBody(BaseModel):
    domain_id: str
    yaml_text: str
    name: str = 'default'


@router.get('')
def list_ontologies(domain_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(LightOntology)
    if domain_id:
        stmt = stmt.where(LightOntology.domain_id == domain_id)
    rows = db.scalars(stmt).all()
    return [{'id': r.id, 'domain_id': r.domain_id, 'name': r.name, 'version': r.version} for r in rows]


@router.post('')
def save_ontology(body: SaveBody, db: Session = Depends(get_db)):
    if not db.get(Domain, body.domain_id):
        raise HTTPException(404, 'domain not found')
    try:
        row = save_light_ontology(db, body.domain_id, body.yaml_text, body.name)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(400, f'invalid light ontology yaml: {e}')
    return {'id': row.id, 'version': row.version}

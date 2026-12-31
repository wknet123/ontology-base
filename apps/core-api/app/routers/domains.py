from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Domain
from ..db import get_db
from ..auth import require_token
from ..schemas import DomainCreate, DomainRead

router = APIRouter(prefix='/api/v1/domains', tags=['domains'], dependencies=[Depends(require_token)])


@router.get('', response_model=list[DomainRead])
def list_domains(db: Session = Depends(get_db)):
    return db.scalars(select(Domain).order_by(Domain.name)).all()


@router.post('', response_model=DomainRead, status_code=201)
def create_domain(body: DomainCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Domain).where(Domain.name == body.name)):
        raise HTTPException(409, 'domain already exists')
    d = Domain(**body.model_dump())
    db.add(d); db.commit(); db.refresh(d)
    return d

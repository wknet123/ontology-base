from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Document, Chunk, Source
from ..db import get_db
from ..gateway import gw
from ..services.ontology_store import get_light_ontology
from ..services.extract import extract_document

router = APIRouter(prefix='/api/v1/documents', tags=['documents'])


@router.get('')
def list_documents(db: Session = Depends(get_db)):
    rows = db.scalars(select(Document).order_by(Document.created_at.desc()).limit(100)).all()
    return [{'id': d.id, 'title': d.title, 'source_id': d.source_id, 'hash': d.hash} for d in rows]


@router.get('/{doc_id}')
def get_document(doc_id: str, db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, 'document not found')
    chunks = db.scalars(select(Chunk).where(Chunk.document_id == doc_id).order_by(Chunk.seq)).all()
    return {'document': {'id': d.id, 'title': d.title, 'source_id': d.source_id},
            'chunks': [{'seq': c.seq, 'heading_path': c.heading_path, 'page': c.page,
                        'text': c.text[:500], 'has_embedding': c.embedding is not None} for c in chunks]}


@router.get('/{doc_id}/references')
def document_references(doc_id: str, db: Session = Depends(get_db)):
    from sqlalchemy import func
    from ontology_metamodel import Evidence
    if not db.get(Document, doc_id):
        raise HTTPException(404, 'document not found')
    chids = select(Chunk.id).where(Chunk.document_id == doc_id)
    chunks = db.scalar(select(func.count()).select_from(Chunk).where(Chunk.document_id == doc_id)) or 0
    evidence = db.scalar(select(func.count()).select_from(Evidence).where(Evidence.chunk_id.in_(chids))) or 0
    return {'chunks': chunks, 'evidence': evidence, 'total': evidence}


@router.delete('/{doc_id}')
def delete_document(doc_id: str, force: bool = False, db: Session = Depends(get_db)):
    from sqlalchemy import func
    from ontology_metamodel import Evidence
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, 'document not found')
    chids = select(Chunk.id).where(Chunk.document_id == doc_id)
    evidence = db.scalar(select(func.count()).select_from(Evidence).where(Evidence.chunk_id.in_(chids))) or 0
    if evidence > 0 and not force:
        raise HTTPException(409, detail={'message': '文档被证据引用，需 force=true 强制删除', 'references': {'evidence': evidence}})
    db.delete(d); db.commit()
    return {'deleted': doc_id, 'forced': force}


@router.post('/{doc_id}/extract')
def re_extract(doc_id: str, db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, 'document not found')
    src = db.get(Source, d.source_id)
    lo = get_light_ontology(db, src.domain_id)
    if not lo:
        raise HTTPException(400, 'no light ontology for domain')
    stats = extract_document(db, gw, doc_id, lo)
    db.commit()
    return stats

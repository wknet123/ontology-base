import hashlib
from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, File
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Document, Chunk, Source, Domain, cleanup_document
from light_ontology import parse_file, chunk_blocks
from ..services import storage
from ..db import get_db
from ..gateway import gw
from ..services.ontology_store import get_light_ontology
from ..services.extract import extract_document

router = APIRouter(prefix='/api/v1/documents', tags=['documents'])


@router.get('')
def list_documents(source_id: str | None = None, db: Session = Depends(get_db)):
    from sqlalchemy import func
    stmt = select(Document)
    if source_id:
        stmt = stmt.where(Document.source_id == source_id)
    rows = db.scalars(stmt.order_by(Document.created_at.desc()).limit(200)).all()
    out = []
    for d in rows:
        cc = db.scalar(select(func.count()).select_from(Chunk).where(Chunk.document_id == d.id)) or 0
        out.append({'id': d.id, 'title': d.title, 'source_id': d.source_id, 'hash': d.hash, 'chunks': cc})
    return out


@router.get('/{doc_id}')
def get_document(doc_id: str, db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, 'document not found')
    chunks = db.scalars(select(Chunk).where(Chunk.document_id == doc_id).order_by(Chunk.seq)).all()
    return {'document': {'id': d.id, 'title': d.title, 'source_id': d.source_id},
            'chunks': [{'seq': c.seq, 'heading_path': c.heading_path, 'page': c.page,
                        'text': c.text, 'has_embedding': c.embedding is not None} for c in chunks]}


@router.get('/{doc_id}/instances')
def document_instances(doc_id: str, db: Session = Depends(get_db)):
    from ontology_metamodel import Evidence, Instance, Concept
    if not db.get(Document, doc_id):
        raise HTTPException(404, 'document not found')
    chids = select(Chunk.id).where(Chunk.document_id == doc_id)
    iids = select(Evidence.instance_id).where(Evidence.chunk_id.in_(chids))
    insts = db.scalars(select(Instance).where(Instance.id.in_(iids))).all()
    out = []
    for i in insts:
        c = db.get(Concept, i.concept_id)
        out.append({'id': i.id, 'natural_key': i.natural_key, 'concept': c.name if c else None, 'attrs': i.attrs, 'confidence': i.confidence})
    return out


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
    cleanup = cleanup_document(db, doc_id)
    if d.raw_uri:
        storage.delete_object(storage.key_from_uri(d.raw_uri))
    db.delete(d); db.commit()
    return {'deleted': doc_id, 'forced': force, 'ontology_cleanup': cleanup}


@router.get('/{doc_id}/raw')
def raw_document(doc_id: str, db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d or not d.raw_uri:
        raise HTTPException(404, 'raw file not stored')
    data = storage.get_object(storage.key_from_uri(d.raw_uri))
    return Response(content=data, media_type='application/octet-stream', headers={'Content-Disposition': f'attachment; filename="{d.title}"'})


@router.post('/{doc_id}/replace')
async def replace_document(doc_id: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, 'document not found')
    content = await file.read()
    src = db.get(Source, d.source_id)
    lo = get_light_ontology(db, src.domain_id)
    if d.raw_uri:
        storage.delete_object(storage.key_from_uri(d.raw_uri))
    for c in db.scalars(select(Chunk).where(Chunk.document_id == doc_id)).all():
        db.delete(c)
    d.title = file.filename
    d.hash = hashlib.sha256(content).hexdigest()
    try:
        dom = db.get(Domain, src.domain_id) if src.domain_id else None
        d.raw_uri = storage.put_object(storage.doc_key(dom.name if dom else None, src.id, doc_id, file.filename), content)
    except Exception:
        d.raw_uri = ''
    db.flush()
    blocks = parse_file(file.filename, content)
    for dr in chunk_blocks(blocks):
        db.add(Chunk(document_id=doc_id, seq=dr.seq, text=dr.text, heading_path=dr.heading_path, page=dr.page))
    db.flush()
    stats = extract_document(db, gw, doc_id, lo) if lo else {}
    db.commit()
    return {'ok': True, 'document_id': doc_id, 'stats': stats}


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

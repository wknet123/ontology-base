from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ontology_metamodel import Source, IngestJob
from ..db import get_db
from ..gateway import gw
from ..services.ontology_store import save_light_ontology, get_light_ontology
from ..services.ingest import ingest_bytes

router = APIRouter(prefix='/api/v1', tags=['ingestion'])


@router.post('/upload')
async def upload(file: UploadFile = File(...), domain_id: str = Form(...),
                 light_ontology: str | None = Form(None), source_name: str = Form('upload'),
                 db: Session = Depends(get_db)):
    content = await file.read()
    src = db.scalar(select(Source).where(Source.name == source_name, Source.kind == 'upload'))
    if not src:
        src = Source(kind='upload', domain_id=domain_id, name=source_name, config={'filename': file.filename})
        db.add(src); db.flush()
    if light_ontology:
        save_light_ontology(db, domain_id, light_ontology)
    lo = get_light_ontology(db, domain_id)
    if not lo:
        raise HTTPException(400, 'no light ontology for domain; provide light_ontology yaml')
    db.commit()
    job = IngestJob(source_id=src.id, kind='extract', state='running')
    db.add(job); db.commit()
    try:
        doc_id, stats = ingest_bytes(db, gw, src, file.filename, content, lo)
        job.state = 'succeeded'; job.stats = stats; db.commit()
    except Exception as e:
        db.rollback()
        job = db.get(IngestJob, job.id)
        job.state = 'failed'; job.error = str(e)[:500]; db.commit()
        raise HTTPException(500, f'ingest failed: {e}')
    return {'document_id': doc_id, 'source_id': src.id, 'job_id': job.id, 'stats': stats}

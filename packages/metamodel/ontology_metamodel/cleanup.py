"""Ontology synchronization on resource deletion: remove derived instances/evidence and orphaned auto concepts."""
from sqlalchemy import select, or_, func
from .models import (Document, Chunk, Evidence, Instance, Concept, Mapping, Alignment, Source)


def cleanup_document(db, doc_id: str) -> dict:
    chids = {c.id for c in db.scalars(select(Chunk).where(Chunk.document_id == doc_id)).all()}
    if not chids:
        return {'removed_instances': 0, 'removed_evidence': 0}
    evs = db.scalars(select(Evidence).where(Evidence.chunk_id.in_(chids))).all()
    iids = {e.instance_id for e in evs}
    removed_inst = 0; removed_ev = 0
    for iid in iids:
        all_ev = db.scalars(select(Evidence).where(Evidence.instance_id == iid)).all()
        other = [e for e in all_ev if e.chunk_id not in chids]
        if not other:
            inst = db.get(Instance, iid)
            if inst:
                db.delete(inst); removed_inst += 1
        else:
            for e in all_ev:
                if e.chunk_id in chids:
                    db.delete(e); removed_ev += 1
    db.flush()
    return {'removed_instances': removed_inst, 'removed_evidence': removed_ev}


def cleanup_source(db, source_id: str) -> dict:
    docs = db.scalars(select(Document).where(Document.source_id == source_id)).all()
    inst_removed = 0; ev_removed = 0
    for d in docs:
        r = cleanup_document(db, d.id)
        inst_removed += r['removed_instances']; ev_removed += r['removed_evidence']
    src = db.get(Source, source_id)
    domain_id = src.domain_id if src else None
    pruned = 0
    if domain_id:
        cand = db.scalars(select(Concept).where(Concept.domain_id == domain_id, Concept.gen_status == 'auto')).all()
        for c in cand:
            if c.cert_state in ('reviewed', 'certified'):
                continue
            inst_count = db.scalar(select(func.count()).select_from(Instance).where(Instance.concept_id == c.id)) or 0
            other_map = db.scalar(select(func.count()).select_from(Mapping).where(Mapping.subject_type == 'concept', Mapping.subject_id == c.id, Mapping.source_id != source_id)) or 0
            align_count = db.scalar(select(func.count()).select_from(Alignment).where(or_(Alignment.left_concept == c.id, Alignment.right_concept == c.id))) or 0
            if inst_count == 0 and other_map == 0 and align_count == 0:
                db.delete(c); pruned += 1
    db.flush()
    return {'removed_instances': inst_removed, 'removed_evidence': ev_removed, 'pruned_concepts': pruned}

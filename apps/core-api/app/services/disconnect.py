"""Soft disconnect: mark source disconnected, preserve ontology, compute affected elements."""
from sqlalchemy import select, or_
from ontology_metamodel import (Source, Mapping, Document, Chunk, Evidence, Instance, Relationship)


def disconnected_sets(db):
    disc_sources = {s.id for s in db.scalars(select(Source).where(Source.status == 'disconnected')).all()}
    if not disc_sources:
        return set(), set(), set(), set()
    disc_concepts = {m.subject_id for m in db.scalars(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.source_id.in_(disc_sources))).all()}
    disc_docs = {d.id for d in db.scalars(select(Document).where(Document.source_id.in_(disc_sources))).all()}
    disc_chunks = {c.id for c in db.scalars(select(Chunk).where(Chunk.document_id.in_(disc_docs))).all()} if disc_docs else set()
    disc_insts = {e.instance_id for e in db.scalars(select(Evidence).where(Evidence.chunk_id.in_(disc_chunks))).all()} if disc_chunks else set()
    if disc_concepts:
        disc_insts |= {i.id for i in db.scalars(select(Instance).where(Instance.concept_id.in_(disc_concepts))).all()}
    return disc_sources, disc_concepts, disc_insts, disc_docs


def disconnect_source(db, source_id):
    s = db.get(Source, source_id)
    if not s:
        return None
    s.status = 'disconnected'
    db.flush()
    disc_sources, disc_concepts, disc_insts, disc_docs = disconnected_sets(db)
    rels = db.scalars(select(Relationship).where(or_(Relationship.from_concept.in_(disc_concepts), Relationship.to_concept.in_(disc_concepts)))).all() if disc_concepts else []
    affected = {'concepts': len(disc_concepts), 'instances': len(disc_insts), 'documents': len(disc_docs), 'relationships': len(rels)}
    db.commit()
    return {'status': 'disconnected', 'affected': affected}

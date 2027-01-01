"""Referential integrity: count ontology references to a resource before deletion."""
from sqlalchemy import select, func, or_
from ontology_metamodel import (Mapping, Document, CatalogTable, IngestJob, Chunk, Evidence,
                                Instance, Attribute, Relationship, Alignment, Metric)


def _count(db, model, *criteria):
    return db.scalar(select(func.count()).select_from(model).where(*criteria)) or 0


def source_refs(db, sid):
    mappings = _count(db, Mapping, Mapping.source_id == sid)
    documents = _count(db, Document, Document.source_id == sid)
    catalog = _count(db, CatalogTable, CatalogTable.source_id == sid)
    jobs = _count(db, IngestJob, IngestJob.source_id == sid)
    return {'mappings': mappings, 'documents': documents, 'catalog_tables': catalog, 'jobs': jobs, 'total': mappings + documents + catalog}


def document_refs(db, did):
    chunks = _count(db, Chunk, Chunk.document_id == did)
    chids = select(Chunk.id).where(Chunk.document_id == did)
    evidence = _count(db, Evidence, Evidence.chunk_id.in_(chids))
    instances = db.scalar(select(func.count(func.distinct(Evidence.instance_id))).where(Evidence.chunk_id.in_(chids))) or 0
    return {'chunks': chunks, 'evidence': evidence, 'instances': instances, 'total': evidence}


def concept_refs(db, cid):
    attrs = _count(db, Attribute, Attribute.concept_id == cid)
    rels = _count(db, Relationship, or_(Relationship.from_concept == cid, Relationship.to_concept == cid))
    instances = _count(db, Instance, Instance.concept_id == cid)
    aligns = _count(db, Alignment, or_(Alignment.left_concept == cid, Alignment.right_concept == cid))
    mappings = _count(db, Mapping, Mapping.subject_type == 'concept', Mapping.subject_id == cid)
    metrics = _count(db, Metric, Metric.concept_id == cid)
    return {'attributes': attrs, 'relationships': rels, 'instances': instances, 'alignments': aligns, 'mappings': mappings, 'metrics': metrics,
            'total': instances + aligns + rels + mappings + metrics}

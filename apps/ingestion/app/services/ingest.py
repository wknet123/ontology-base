"""Shared ingest pipeline: bytes -> parse -> chunk -> document/chunk -> extract."""
import hashlib
from ontology_metamodel import Document, Chunk, Domain
from light_ontology import parse_file, chunk_blocks
from .extract import extract_document
from . import storage


def remove_document(db, doc_id: str) -> None:
    from ontology_metamodel import cleanup_document
    d = db.get(Document, doc_id)
    if not d:
        return
    cleanup_document(db, doc_id)
    if d.raw_uri:
        storage.delete_object(storage.key_from_uri(d.raw_uri))
    db.delete(d); db.flush()


def ingest_bytes(db, gw, source, filename: str, content: bytes, lo, external_id: str | None = None) -> tuple[str, dict]:
    blocks = parse_file(filename, content)
    drafts = chunk_blocks(blocks)
    if not drafts:
        raise ValueError('no text parsed from file')
    doc = Document(source_id=source.id, title=filename, raw_uri='',
                   hash=hashlib.sha256(content).hexdigest(), external_id=external_id, parsed={'blocks': len(blocks)})
    db.add(doc); db.flush()
    try:
        dom = db.get(Domain, source.domain_id) if source.domain_id else None
        doc.raw_uri = storage.put_object(storage.doc_key(dom.name if dom else None, source.id, doc.id, filename), content)
    except Exception:
        pass
    for d in drafts:
        db.add(Chunk(document_id=doc.id, seq=d.seq, text=d.text, heading_path=d.heading_path, page=d.page))
    db.flush()
    stats = extract_document(db, gw, doc.id, lo)
    return doc.id, stats

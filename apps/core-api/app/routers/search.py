"""Hybrid retrieval: keyword + vector recall -> RRF fusion -> Nemotron rerank.
Covers concept / instance / chunk layers; domain / source / cross_domain scopes."""
import json
import math
from fastapi import APIRouter, Depends
from sqlalchemy import select, or_, cast, String, text
from sqlalchemy.orm import Session
from ontology_metamodel import (Concept, Domain, Mapping, Instance, Chunk, Evidence,
                                Alignment, Document, Source)
from model_gateway import ModelGateway
from ..db import get_db
from ..auth import require_token
from ..schemas import SearchRequest, SearchResponse, SearchHit

router = APIRouter(prefix='/api/v1/search', tags=['search'], dependencies=[Depends(require_token)])
_gw = ModelGateway()
RRF_K = 60


def _vlit(v) -> str:
    return '[' + ','.join(f'{x:.6f}' for x in v) + ']'


def _kw_concepts(db, q, domains, sources, certified_only, k):
    stmt = select(Concept)
    if domains:
        stmt = stmt.where(Concept.domain_id.in_(domains))
    if sources:
        stmt = stmt.where(Concept.id.in_(select(Mapping.subject_id).where(Mapping.subject_type == 'concept', Mapping.source_id.in_(sources))))
    like = f'%{q}%'
    stmt = stmt.where(or_(Concept.name.ilike(like), Concept.display_name.ilike(like), Concept.description.ilike(like), cast(Concept.synonyms, String).ilike(like)))
    if certified_only:
        stmt = stmt.where(Concept.cert_state == 'certified')
    return db.scalars(stmt.limit(k)).all()


def _vec_concepts(db, qv, domains, sources, k):
    where = ['embedding IS NOT NULL']; p = {'q': _vlit(qv), 'k': k}
    if domains:
        where.append('domain_id = ANY(:domains)'); p['domains'] = domains
    if sources:
        where.append("id IN (SELECT subject_id FROM mapping WHERE subject_type='concept' AND source_id = ANY(:sources))"); p['sources'] = sources
    sql = f"SELECT id, (embedding <=> CAST(:q AS halfvec)) AS dist FROM concept WHERE {' AND '.join(where)} ORDER BY embedding <=> CAST(:q AS halfvec) LIMIT :k"
    return [(r.id, float(r.dist)) for r in db.execute(text(sql), p).all()]


def _vec_chunks(db, qv, domains, sources, k):
    where = ['c.embedding IS NOT NULL']; p = {'q': _vlit(qv), 'k': k}
    if domains:
        where.append('s.domain_id = ANY(:domains)'); p['domains'] = domains
    if sources:
        where.append('d.source_id = ANY(:sources)'); p['sources'] = sources
    sql = (f"SELECT c.id, c.document_id, (c.embedding <=> CAST(:q AS halfvec)) AS dist "
           f"FROM chunk c JOIN document d ON c.document_id=d.id JOIN source s ON d.source_id=s.id "
           f"WHERE {' AND '.join(where)} ORDER BY c.embedding <=> CAST(:q AS halfvec) LIMIT :k")
    return [(r.id, r.document_id, float(r.dist)) for r in db.execute(text(sql), p).all()]


def _kw_instances(db, q, domains, sources, k):
    stmt = select(Instance)
    if domains:
        stmt = stmt.where(Instance.concept_id.in_(select(Concept.id).where(Concept.domain_id.in_(domains))))
    if sources:
        stmt = stmt.where(Instance.concept_id.in_(select(Mapping.subject_id).where(Mapping.subject_type == 'concept', Mapping.source_id.in_(sources))))
    like = f'%{q}%'
    stmt = stmt.where(or_(Instance.natural_key.ilike(like), cast(Instance.attrs, String).ilike(like)))
    return db.scalars(stmt.limit(k)).all()


def _sig(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(min(x, 30), -30)))


@router.post('', response_model=SearchResponse)
def search(body: SearchRequest, db: Session = Depends(get_db)):
    q = body.query
    domains = body.domains if body.mode == 'domain' else []
    sources = body.sources if body.mode == 'source' else []
    layers = body.layers or ['concept', 'instance', 'chunk']
    k = max(body.top_k, 10)
    cands: dict = {}

    def add(typ, oid, rank, text):
        key = (typ, oid)
        c = cands.setdefault(key, {'rrf': 0.0, 'text': text, 'type': typ, 'id': oid})
        c['rrf'] += 1.0 / (RRF_K + rank + 1)
        if len(text) > len(c['text']):
            c['text'] = text

    qv = None
    def qvec():
        nonlocal qv
        if qv is None:
            qv = _gw.embed([q])[0]
        return qv

    pipe = body.pipeline
    if 'concept' in layers and pipe in ('hybrid', 'keyword'):
        for i, c in enumerate(_kw_concepts(db, q, domains, sources, body.certified_only, k)):
            add('concept', c.id, i, f'{c.name} {c.display_name} {c.description}')
    if 'concept' in layers and pipe in ('hybrid', 'vector'):
        for i, (cid, dist) in enumerate(_vec_concepts(db, qvec(), domains, sources, k)):
            c = db.get(Concept, cid)
            if c and (not body.certified_only or c.cert_state == 'certified'):
                add('concept', cid, i, f'{c.name} {c.display_name} {c.description}')

    vchunks = []
    if ('instance' in layers or 'chunk' in layers) and pipe in ('hybrid', 'vector'):
        vchunks = _vec_chunks(db, qvec(), domains, sources, k)
        if 'chunk' in layers:
            for i, (chid, docid, dist) in enumerate(vchunks):
                ch = db.get(Chunk, chid)
                if ch:
                    add('chunk', chid, i, ch.text[:300])
        if 'instance' in layers and vchunks:
            chids = [x[0] for x in vchunks]
            evs = db.scalars(select(Evidence).where(Evidence.chunk_id.in_(chids))).all()
            seen = []
            for e in evs:
                if e.instance_id not in seen:
                    seen.append(e.instance_id)
            for i, iid in enumerate(seen):
                inst = db.get(Instance, iid)
                if inst:
                    add('instance', iid, i, inst.natural_key + ' ' + json.dumps(inst.attrs, ensure_ascii=False))

    if 'instance' in layers and pipe in ('hybrid', 'keyword'):
        for i, inst in enumerate(_kw_instances(db, q, domains, sources, k)):
            add('instance', inst.id, i, inst.natural_key + ' ' + json.dumps(inst.attrs, ensure_ascii=False))

    expanded: list[str] = []
    if body.mode == 'cross_domain':
        cids = [oid for (t, oid) in cands if t == 'concept']
        if cids:
            als = db.scalars(select(Alignment).where(or_(Alignment.left_concept.in_(cids), Alignment.right_concept.in_(cids)), Alignment.kind == 'equivalent')).all()
            for a in als:
                other = a.right_concept if a.left_concept in cids else a.left_concept
                if ('concept', other) not in cands:
                    c = db.get(Concept, other)
                    if c:
                        add('concept', other, 50, f'{c.name} {c.display_name} {c.description}')
                        expanded.append(c.name)

    items = sorted(cands.values(), key=lambda c: c['rrf'], reverse=True)[:40]
    if body.rerank and pipe in ('hybrid', 'vector') and items:
        try:
            rr = _gw.rerank(q, [c['text'][:500] for c in items])
            for r in rr:
                if 0 <= r['index'] < len(items):
                    items[r['index']]['rerank'] = r['score']
        except Exception:
            pass
    for c in items:
        c['score'] = _sig(c['rerank']) if 'rerank' in c else c['rrf']
    items.sort(key=lambda c: c['score'], reverse=True)
    items = items[:body.top_k]

    doms = {d.id: d.name for d in db.scalars(select(Domain)).all()}
    hits: list[SearchHit] = []
    for c in items:
        t, oid, sc = c['type'], c['id'], round(float(c['score']), 4)
        if t == 'concept':
            o = db.get(Concept, oid)
            hits.append(SearchHit(id=oid, type='concept', name=o.name, display_name=o.display_name, description=o.description, domain_id=o.domain_id, domain_name=doms.get(o.domain_id), cert_state=o.cert_state, score=sc))
        elif t == 'instance':
            o = db.get(Instance, oid); co = db.get(Concept, o.concept_id)
            evs = db.scalars(select(Evidence).where(Evidence.instance_id == oid).limit(5)).all()
            hits.append(SearchHit(id=oid, type='instance', name=o.natural_key, description=json.dumps(o.attrs, ensure_ascii=False)[:200], domain_id=co.domain_id if co else None, domain_name=doms.get(co.domain_id) if co else None, cert_state=co.cert_state if co else 'draft', score=sc, extra={'concept_id': o.concept_id, 'confidence': o.confidence, 'evidence': [{'attr': e.attr_name, 'chunk_id': e.chunk_id, 'span': [e.span_start, e.span_end], 'score': e.score} for e in evs]}))
        else:
            o = db.get(Chunk, oid); doc = db.get(Document, o.document_id); src = db.get(Source, doc.source_id) if doc else None
            hits.append(SearchHit(id=oid, type='chunk', name=o.heading_path or f'chunk{o.seq}', description=o.text[:200], domain_id=src.domain_id if src else None, domain_name=doms.get(src.domain_id) if src else None, cert_state='draft', score=sc, extra={'document_id': o.document_id, 'page': o.page}))
    return SearchResponse(query=q, mode=body.mode, hits=hits, expanded_terms=expanded)

"""Hybrid retrieval: keyword + vector recall -> RRF fusion -> Nemotron rerank.
Covers concept / instance / chunk layers; domain / source / cross_domain scopes."""
import html
import json
import math
import re
from fastapi import APIRouter, Depends
from sqlalchemy import select, or_, cast, String, text
from sqlalchemy.orm import Session
from ontology_metamodel import (Concept, Domain, Mapping, Instance, Chunk, Evidence,
                                Alignment, Document, Source, Attribute, Metric)
from model_gateway import ModelGateway
from ..db import get_db
from ..auth import require_token
from ..schemas import SearchRequest, SearchResponse, SearchHit
from ..services.disconnect import disconnected_sets

router = APIRouter(prefix='/api/v1/search', tags=['search'], dependencies=[Depends(require_token)])
_gw = ModelGateway()
RRF_K = 60


def _vlit(v) -> str:
    return '[' + ','.join(f'{x:.6f}' for x in v) + ']'


def _kw_concepts(db, q, domains, concept_scope, certified_only, k):
    stmt = select(Concept)
    if domains:
        stmt = stmt.where(Concept.domain_id.in_(domains))
    if concept_scope is not None:
        stmt = stmt.where(Concept.id.in_(concept_scope))
    like = f'%{q}%'
    stmt = stmt.where(or_(Concept.name.ilike(like), Concept.display_name.ilike(like), Concept.description.ilike(like), cast(Concept.synonyms, String).ilike(like)))
    if certified_only:
        stmt = stmt.where(Concept.cert_state == 'certified')
    return db.scalars(stmt.limit(k)).all()


def _vec_concepts(db, qv, domains, concept_scope, k):
    where = ['embedding IS NOT NULL']; p = {'q': _vlit(qv), 'k': k}
    if domains:
        where.append('domain_id = ANY(:domains)'); p['domains'] = domains
    if concept_scope is not None:
        where.append('id = ANY(:cids)'); p['cids'] = concept_scope
    sql = f"SELECT id, (embedding <=> CAST(:q AS halfvec)) AS dist FROM concept WHERE {' AND '.join(where)} ORDER BY embedding <=> CAST(:q AS halfvec) LIMIT :k"
    return [(r.id, float(r.dist)) for r in db.execute(text(sql), p).all()]


def _vec_chunks(db, qv, domains, doc_scope, k):
    where = ['c.embedding IS NOT NULL']; p = {'q': _vlit(qv), 'k': k}
    if domains:
        where.append('s.domain_id = ANY(:domains)'); p['domains'] = domains
    if doc_scope is not None:
        where.append('c.document_id = ANY(:dids)'); p['dids'] = doc_scope
    sql = (f"SELECT c.id, c.document_id, (c.embedding <=> CAST(:q AS halfvec)) AS dist "
           f"FROM chunk c JOIN document d ON c.document_id=d.id JOIN source s ON d.source_id=s.id "
           f"WHERE {' AND '.join(where)} ORDER BY c.embedding <=> CAST(:q AS halfvec) LIMIT :k")
    return [(r.id, r.document_id, float(r.dist)) for r in db.execute(text(sql), p).all()]


def _kw_instances(db, q, domains, instance_scope, k):
    stmt = select(Instance)
    if domains:
        stmt = stmt.where(Instance.concept_id.in_(select(Concept.id).where(Concept.domain_id.in_(domains))))
    if instance_scope is not None:
        stmt = stmt.where(Instance.id.in_(instance_scope))
    like = f'%{q}%'
    stmt = stmt.where(or_(Instance.natural_key.ilike(like), cast(Instance.attrs, String).ilike(like)))
    return db.scalars(stmt.limit(k)).all()


def _sig(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(min(x, 30), -30)))


def _highlight(text: str, q: str) -> str:
    if not text:
        return ''
    text = html.escape(text)
    terms = [q] + [t for t in re.split(r'[\s,，、]+', q) if len(t) >= 2]
    seen = set(); uniq = []
    for t in terms:
        if t and t.lower() not in seen:
            seen.add(t.lower()); uniq.append(t)
    pattern = '|'.join(re.escape(t) for t in sorted(uniq, key=len, reverse=True))
    if not pattern:
        return text
    return re.sub(f'({pattern})', r'<em>\1</em>', text, flags=re.IGNORECASE)


@router.post('', response_model=SearchResponse)
def search(body: SearchRequest, db: Session = Depends(get_db)):
    q = body.query
    domains = body.domains if body.mode == 'domain' else []
    sources = body.sources if body.mode == 'source' else []
    concept_scope = None; instance_scope = None; doc_scope = None
    if sources:
        doc_ids = [d.id for d in db.scalars(select(Document).where(Document.source_id.in_(sources))).all()]
        chunk_ids = [c.id for c in db.scalars(select(Chunk).where(Chunk.document_id.in_(doc_ids))).all()] if doc_ids else []
        inst_via_doc = list({e.instance_id for e in db.scalars(select(Evidence).where(Evidence.chunk_id.in_(chunk_ids))).all()}) if chunk_ids else []
        map_concepts = list({m.subject_id for m in db.scalars(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.source_id.in_(sources))).all()})
        inst_via_map = [i.id for i in db.scalars(select(Instance).where(Instance.concept_id.in_(map_concepts))).all()] if map_concepts else []
        inst_concepts = [i.concept_id for i in db.scalars(select(Instance).where(Instance.id.in_(inst_via_doc))).all()] if inst_via_doc else []
        concept_scope = list(set(map_concepts) | set(inst_concepts))
        instance_scope = list(set(inst_via_doc) | set(inst_via_map))
        doc_scope = doc_ids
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
        for i, c in enumerate(_kw_concepts(db, q, domains, concept_scope, body.certified_only, k)):
            add('concept', c.id, i, f'{c.name} {c.display_name} {c.description}')
    if 'concept' in layers and pipe in ('hybrid', 'vector'):
        for i, (cid, dist) in enumerate(_vec_concepts(db, qvec(), domains, concept_scope, k)):
            c = db.get(Concept, cid)
            if c and (not body.certified_only or c.cert_state == 'certified'):
                add('concept', cid, i, f'{c.name} {c.display_name} {c.description}')

    vchunks = []
    if ('instance' in layers or 'chunk' in layers) and pipe in ('hybrid', 'vector'):
        vchunks = _vec_chunks(db, qvec(), domains, doc_scope, k)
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
        for i, inst in enumerate(_kw_instances(db, q, domains, instance_scope, k)):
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

    def src_of(source_id):
        s = db.get(Source, source_id) if source_id else None
        return (s.name, s.kind) if s else (None, None)

    hits: list[SearchHit] = []
    for c in items:
        t, oid, sc = c['type'], c['id'], round(float(c['score']), 4)
        if t == 'concept':
            o = db.get(Concept, oid)
            attrs = db.scalars(select(Attribute).where(Attribute.concept_id == oid).limit(12)).all()
            metrics = db.scalars(select(Metric).where(Metric.concept_id == oid)).all()
            mp = db.scalar(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.subject_id == oid))
            sname, skind = src_of(mp.source_id if mp else None)
            title = o.display_name or o.name
            content = o.description + ('；同义词：' + '、'.join(o.synonyms) if o.synonyms else '')
            location = ('表 ' + mp.locator.get('table', '')) if mp else '本体概念'
            hits.append(SearchHit(id=oid, type='concept', name=o.name, display_name=o.display_name,
                                  description=o.description, domain_id=o.domain_id, domain_name=doms.get(o.domain_id),
                                  cert_state=o.cert_state, score=sc, title=title, content=content,
                                  highlighted=_highlight(content, q), source_name=sname, source_kind=skind,
                                  location=location, citation=f'{title} · {doms.get(o.domain_id)}域',
                                  attributes=[{'name': a.name, 'value': a.dtype, 'description': a.description} for a in attrs],
                                  extra={'metrics': [{'name': m.name, 'sql': m.sql_text} for m in metrics]}))
        elif t == 'instance':
            o = db.get(Instance, oid); co = db.get(Concept, o.concept_id)
            evs = db.scalars(select(Evidence).where(Evidence.instance_id == oid).limit(6)).all()
            evidence = []; sname = None; skind = None; doc_title = ''
            for e in evs:
                ch = db.get(Chunk, e.chunk_id) if e.chunk_id else None
                txt = ch.text[e.span_start:e.span_end] if ch and e.span_end > e.span_start else ''
                evidence.append({'attr': e.attr_name, 'text': txt, 'score': e.score})
                if ch and not sname:
                    doc = db.get(Document, ch.document_id)
                    if doc:
                        sname, skind = src_of(doc.source_id); doc_title = doc.title
            title = o.natural_key
            content = '；'.join(f'{k}: {v}' for k, v in (o.attrs or {}).items())
            hits.append(SearchHit(id=oid, type='instance', name=o.natural_key, display_name=o.natural_key,
                                  description=content[:200], domain_id=co.domain_id if co else None,
                                  domain_name=doms.get(co.domain_id) if co else None, cert_state=co.cert_state if co else 'draft',
                                  score=sc, title=title, content=content, highlighted=_highlight(content, q),
                                  source_name=sname, source_kind=skind, location=(co.name if co else '') + ' 实例',
                                  citation=(f'{title} · {doc_title}' if doc_title else title),
                                  attributes=[{'name': k, 'value': v} for k, v in (o.attrs or {}).items()],
                                  evidence=evidence, extra={'concept_id': o.concept_id, 'confidence': o.confidence}))
        else:
            o = db.get(Chunk, oid); doc = db.get(Document, o.document_id)
            sname, skind = src_of(doc.source_id if doc else None)
            title = doc.title if doc else '文档'
            content = o.text
            location = (o.heading_path or '') + (f' · 第{o.page}页' if o.page else '')
            hits.append(SearchHit(id=oid, type='chunk', name=o.heading_path or f'chunk{o.seq}', display_name=title,
                                  description=o.text[:200], domain_id=None, domain_name=None, cert_state='draft',
                                  score=sc, title=title, content=content, highlighted=_highlight(content, q),
                                  source_name=sname, source_kind=skind, location=location,
                                  citation=f'{title} · {location}', extra={'document_id': o.document_id, 'page': o.page}))
    disc_sources, disc_concepts, disc_insts, disc_docs = disconnected_sets(db)
    for h in hits:
        if h.type == 'concept':
            d = h.id in disc_concepts
        elif h.type == 'instance':
            d = h.id in disc_insts or (h.extra.get('concept_id') in disc_concepts)
        else:
            d = h.extra.get('document_id') in disc_docs
        h.extra['disconnected'] = d
    if not body.include_disconnected:
        hits = [h for h in hits if not h.extra.get('disconnected')]
    groups: dict = {}
    for i, h in enumerate(hits, 1):
        h.extra['index'] = i
        key = h.source_name or '本体概念'
        g = groups.setdefault(key, {'source': key, 'source_kind': h.source_kind, 'hits': []})
        g['hits'].append(h.model_dump())
    return SearchResponse(query=q, mode=body.mode, hits=hits, expanded_terms=expanded, groups=list(groups.values()))

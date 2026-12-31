"""Entity resolution: hard identifiers (phone/contract_no) > name soft-conflict guard > embedding.
Pure embedding similarity is insufficient (different hotlines/people can be very close)."""
from collections import defaultdict
from sqlalchemy import select, or_, text
from ontology_metamodel import Instance, Evidence, InstanceRelation, Concept, LightOntology

DEFAULT_THRESHOLD = 0.15
HARD_KEYS = {'phone', 'contract_no', 'invoice_no', 'id', 'code', 'tel', 'number'}


def _vlit(v) -> str:
    return '[' + ','.join(f'{x:.6f}' for x in v) + ']'


def entity_text(name: str, attrs: dict) -> str:
    parts = [name or ''] + [str(v) for v in (attrs or {}).values() if v is not None]
    return ' '.join(parts)[:500]


def cosine_distance(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return 1.0 - dot / (na * nb) if na and nb else 1.0


def _norm(v) -> str:
    return str(v).strip().lower()


def can_merge(a_attrs, b_attrs, a_emb, b_emb, identity_attrs, threshold) -> bool:
    a_attrs = a_attrs or {}; b_attrs = b_attrs or {}
    for k in HARD_KEYS:
        va, vb = a_attrs.get(k), b_attrs.get(k)
        if va is not None and vb is not None:
            return _norm(va) == _norm(vb)  # hard identifier decides
    for k in (identity_attrs or ['name']):
        va, vb = a_attrs.get(k), b_attrs.get(k)
        if va is not None and vb is not None and _norm(va) != _norm(vb):
            return False  # soft identity conflict blocks merge
    return cosine_distance(a_emb, b_emb) < threshold


def embed_missing(db, gw, instances) -> None:
    missing = [i for i in instances if i.embedding is None]
    if missing:
        vecs = gw.embed([entity_text(i.natural_key, i.attrs) for i in missing])
        for i, v in zip(missing, vecs):
            i.embedding = v
        db.flush()


def nearest_candidates(db, concept_id, vec, exclude_id, limit=8, max_dist=0.5):
    sql = text("SELECT id, (embedding <=> CAST(:q AS halfvec)) AS dist FROM instance "
               "WHERE concept_id=:cid AND embedding IS NOT NULL AND id<>:ex "
               "ORDER BY embedding <=> CAST(:q AS halfvec) LIMIT :lim")
    rows = db.execute(sql, {'q': _vlit(vec), 'cid': concept_id, 'ex': exclude_id or '', 'lim': limit}).all()
    return [(r.id, float(r.dist)) for r in rows if float(r.dist) < max_dist]


def _merge_attrs(inst, attrs):
    merged = dict(inst.attrs or {}); merged.update(attrs or {}); inst.attrs = merged


def resolve_instance(db, gw, concept_id, natural_key, attrs, confidence, identity_attrs=None, threshold=DEFAULT_THRESHOLD):
    identity_attrs = identity_attrs or ['name']
    inst = db.scalar(select(Instance).where(Instance.concept_id == concept_id, Instance.natural_key == natural_key))
    if inst:
        _merge_attrs(inst, attrs); inst.confidence = max(inst.confidence, confidence)
        if inst.embedding is None:
            inst.embedding = gw.embed([entity_text(inst.natural_key, inst.attrs)])[0]
        return inst, False
    vec = gw.embed([entity_text(natural_key, attrs)])[0]
    for cand_id, dist in nearest_candidates(db, concept_id, vec, ''):
        cand = db.get(Instance, cand_id)
        if can_merge(cand.attrs, attrs, cand.embedding, vec, identity_attrs, threshold):
            _merge_attrs(cand, attrs); cand.confidence = max(cand.confidence, confidence)
            return cand, False
    inst = Instance(concept_id=concept_id, natural_key=natural_key, attrs=attrs, confidence=confidence, embedding=vec)
    db.add(inst); db.flush()
    return inst, True


def _identity_map(db, instances):
    from light_ontology import load_yaml
    cids = {i.concept_id for i in instances}
    concepts = db.scalars(select(Concept).where(Concept.id.in_(cids))).all()
    dom_ids = {c.domain_id for c in concepts}
    los = db.scalars(select(LightOntology).where(LightOntology.domain_id.in_(dom_ids))).all()
    dom_map = {}
    for lo in los:
        try:
            parsed = load_yaml(lo.yaml_text)
            dom_map[lo.domain_id] = {e.name: (e.identity_attributes or ['name']) for e in parsed.entity_types}
        except Exception:
            pass
    return {c.id: dom_map.get(c.domain_id, {}).get(c.name, ['name']) for c in concepts}


def consolidate(db, gw, concept_id=None, domain_id=None, threshold=DEFAULT_THRESHOLD) -> dict:
    stmt = select(Instance)
    if concept_id:
        stmt = stmt.where(Instance.concept_id == concept_id)
    if domain_id:
        stmt = stmt.where(Instance.concept_id.in_(select(Concept.id).where(Concept.domain_id == domain_id)))
    instances = db.scalars(stmt).all()
    embed_missing(db, gw, instances)
    ident = _identity_map(db, instances)
    by_concept = defaultdict(list)
    for i in instances:
        by_concept[i.concept_id].append(i)
    merged = 0; groups = 0
    for cid, group in by_concept.items():
        ia = ident.get(cid, ['name'])
        clusters = []
        for inst in group:
            placed = False
            for cl in clusters:
                if can_merge(cl['rep'].attrs, inst.attrs, cl['rep'].embedding, inst.embedding, ia, threshold):
                    cl['members'].append(inst); placed = True; break
            if not placed:
                clusters.append({'rep': inst, 'members': [inst]})
        for cl in clusters:
            if len(cl['members']) < 2:
                continue
            groups += 1
            canonical = max(cl['members'], key=lambda x: x.confidence)
            for dup in cl['members']:
                if dup.id == canonical.id:
                    continue
                cm = dict(canonical.attrs or {})
                for k, v in (dup.attrs or {}).items():
                    cm.setdefault(k, v)
                canonical.attrs = cm
                canonical.confidence = max(canonical.confidence, dup.confidence)
                for e in db.scalars(select(Evidence).where(Evidence.instance_id == dup.id)).all():
                    e.instance_id = canonical.id
                for r in db.scalars(select(InstanceRelation).where(or_(InstanceRelation.from_instance == dup.id, InstanceRelation.to_instance == dup.id))).all():
                    if r.from_instance == dup.id:
                        r.from_instance = canonical.id
                    if r.to_instance == dup.id:
                        r.to_instance = canonical.id
                db.delete(dup); merged += 1
    db.flush()
    return {'merged': merged, 'duplicate_groups': groups, 'remaining': len(instances) - merged}

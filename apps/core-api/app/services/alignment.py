"""Cross-domain concept alignment: name/embedding candidates -> LLM judge -> Alignment."""
import itertools
import json
import math
import re
from sqlalchemy import select
from ontology_metamodel import Concept, Alignment

SYS = '你是本体对齐专家。判断两个业务概念的关系。只输出JSON，不要解释。'


def _norm(s):
    return re.sub(r'[\s_]+', '', (s or '').lower())


def _cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(y * y for y in b))
    return 1.0 - dot / (na * nb) if na and nb else 1.0


def _parse(text):
    text = (text or '').strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r'\{.*\}', text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def discover(db, gw, domains=None, threshold=0.2, max_pairs=40):
    stmt = select(Concept)
    if domains:
        stmt = stmt.where(Concept.domain_id.in_(domains))
    concepts = db.scalars(stmt).all()
    missing = [c for c in concepts if c.embedding is None]
    if missing:
        vecs = gw.embed([f'{c.name} {c.display_name} {c.description}' for c in missing])
        for c, v in zip(missing, vecs):
            c.embedding = v
        db.flush()
    pairs = []
    for a, b in itertools.combinations(concepts, 2):
        if a.domain_id == b.domain_id:
            continue
        name_match = _norm(a.name) == _norm(b.name) or _norm(a.display_name) == _norm(b.display_name)
        emb_close = bool(a.embedding and b.embedding and _cosine(a.embedding, b.embedding) < threshold)
        if name_match or emb_close:
            pairs.append((a, b))
    existing = set()
    for al in db.scalars(select(Alignment)).all():
        existing.add((al.left_concept, al.right_concept)); existing.add((al.right_concept, al.left_concept))
    created = []
    for a, b in pairs[:max_pairs]:
        if (a.id, b.id) in existing:
            continue
        user = (f'概念A: {a.name}（{a.display_name}）- {a.description}\n概念B: {b.name}（{b.display_name}）- {b.description}\n'
                '输出JSON: {"kind":"equivalent/broader/narrower/related/unrelated","confidence":0.0到1.0,"basis":"一句话依据"}')
        try:
            data = _parse(gw.chat([{'role': 'system', 'content': SYS}, {'role': 'user', 'content': user}], max_tokens=200, think=False)) or {}
        except Exception:
            data = {}
        kind = data.get('kind', 'related')
        if kind in ('unrelated', 'related'):
            continue
        al = Alignment(left_concept=a.id, right_concept=b.id, kind=kind, confidence=float(data.get('confidence', 0.6)), basis=data.get('basis', ''), cert_state='draft')
        db.add(al)
        created.append({'left': a.name, 'right': b.name, 'kind': kind, 'confidence': al.confidence, 'basis': al.basis})
        existing.add((a.id, b.id))
    db.flush()
    return {'candidates': len(pairs), 'created': len(created), 'alignments': created}

"""Schema-guided extraction: chunk -> LLM(think=False) -> validate -> normalize -> resolve -> evidence."""
import json
import re
from sqlalchemy import select
from ontology_metamodel import Document, Chunk, Source, Instance, Evidence, InstanceRelation
from light_ontology import prompt_context, validate_extraction, normalize_value
from .ontology_store import ensure_ontology
from .resolution import resolve_instance

SYS = '你是严谨的本体抽取器。只输出JSON，不要解释。属性值必须来自原文；evidence 给出原文精确片段；无法确定的不要抽取。'
TMPL = '输出JSON：{"entities":[{"type":"类型名","natural_key":"唯一标识","confidence":0.0到1.0,"attributes":{},"evidence":{"属性名":"原文片段"}}],"relations":[{"type":"关系名","from_key":"...","to_key":"..."}]}'


def _parse_json(text: str):
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r'\{.*\}', text, re.S)
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            return None
    return None


def extract_document(db, gw, document_id: str, lo) -> dict:
    doc = db.get(Document, document_id)
    src = db.get(Source, doc.source_id)
    domain_id = src.domain_id
    type_map = ensure_ontology(db, gw, domain_id, lo)
    identity_map = {type_map[e.name]: (e.identity_attributes or ['name']) for e in lo.entity_types}
    attr_defs = {e.name: {a.name: a for a in e.attributes} for e in lo.entity_types}
    chunks = db.scalars(select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.seq)).all()
    try:
        vecs = gw.embed([c.text for c in chunks])
        for c, v in zip(chunks, vecs):
            c.embedding = v
    except Exception:
        pass
    ctx = prompt_context(lo)
    key2inst: dict = {}
    stats = {'chunks': len(chunks), 'entities': 0, 'relations': 0, 'evidence': 0, 'errors': []}
    for c in chunks:
        user = ctx + '\n\n待抽取文本：\n' + c.text + '\n\n' + TMPL
        try:
            out = gw.chat([{'role': 'system', 'content': SYS}, {'role': 'user', 'content': user}], max_tokens=2048, think=False)
            data = _parse_json(out)
            if not data:
                stats['errors'].append(f'chunk{c.seq}: no json'); continue
            validate_extraction(data, lo)
        except Exception as e:
            stats['errors'].append(f'chunk{c.seq}: {str(e)[:120]}'); continue
        for ent in data.get('entities', []):
            tname = ent['type']; cid = type_map.get(tname)
            if not cid:
                continue
            nk = str(ent.get('natural_key') or '').strip() or json.dumps(ent.get('attributes', {}), ensure_ascii=False)[:120]
            attrs = {}
            for k, v in (ent.get('attributes') or {}).items():
                ad = attr_defs.get(tname, {}).get(k)
                if ad and ad.values and str(v) not in ad.values:
                    continue
                attrs[k] = normalize_value(ad.type if ad else 'string', v)
            conf = float(ent.get('confidence', 0.7) or 0.7)
            inst, created = resolve_instance(db, gw, cid, nk, attrs, conf, identity_map.get(cid, ['name']))
            if created:
                stats['entities'] += 1
            key2inst[nk] = inst
            for k, snippet in (ent.get('evidence') or {}).items():
                s = str(snippet)
                idx = c.text.find(s)
                score = 1.0 if idx >= 0 else 0.4
                db.add(Evidence(instance_id=inst.id, attr_name=k, chunk_id=c.id,
                                span_start=max(idx, 0), span_end=(idx + len(s)) if idx >= 0 else 0, score=score))
                stats['evidence'] += 1
        for rel in data.get('relations', []):
            fi = key2inst.get(str(rel.get('from_key'))); ti = key2inst.get(str(rel.get('to_key')))
            if fi and ti:
                db.add(InstanceRelation(from_instance=fi.id, to_instance=ti.id, kind=rel['type'], chunk_id=c.id, confidence=0.7))
                stats['relations'] += 1
    db.flush()
    return stats

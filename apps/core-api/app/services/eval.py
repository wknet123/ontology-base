"""Evaluation: retrieval ablation (recall@k/MRR) + answer with/without ontology (LLM judge)."""
import yaml
from sqlalchemy import select
from ontology_metamodel import Domain, Concept, Attribute, Metric, Mapping
from ..routers.search import search as do_search
from ..schemas import SearchRequest
from .alignment import _parse


def load_dataset(path: str) -> dict:
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def _domain_id(db, name):
    d = db.scalar(select(Domain).where(Domain.name == name))
    return d.id if d else None


def retrieval_eval(db, gw, items, k=5):
    configs = [('keyword', 'keyword', False), ('hybrid_no_rerank', 'hybrid', False), ('hybrid', 'hybrid', True)]
    acc = {name: {'recall': [], 'mrr': []} for name, _, _ in configs}
    per_item = []
    for it in items:
        did = _domain_id(db, it['domain']) if it.get('domain') else None
        gold = set(it['gold'])
        row = {'query': it['query'], 'gold': it['gold']}
        for name, pipe, rr in configs:
            req = SearchRequest(query=it['query'], mode=it.get('mode', 'cross_domain'),
                                domains=[did] if did and it.get('mode') == 'domain' else [],
                                top_k=k, pipeline=pipe, rerank=rr, layers=['concept'])
            res = do_search(req, db)
            names = [h.name for h in res.hits]
            recall = len(set(names) & gold) / len(gold) if gold else 0
            mrr = next((1 / rank for rank, n in enumerate(names, 1) if n in gold), 0)
            acc[name]['recall'].append(recall); acc[name]['mrr'].append(mrr)
            row[name] = {'recall': round(recall, 3), 'mrr': round(mrr, 3)}
        per_item.append(row)
    summary = {name: {'recall@k': round(sum(v['recall']) / len(v['recall']), 3), 'MRR': round(sum(v['mrr']) / len(v['mrr']), 3)} for name, v in acc.items()}
    return {'k': k, 'summary': summary, 'items': per_item}


def _build_context(db, question, domain_id):
    req = SearchRequest(query=question, mode='domain', domains=[domain_id], top_k=4, pipeline='hybrid', layers=['concept', 'instance'])
    res = do_search(req, db)
    lines = []
    for h in res.hits:
        if h.type == 'concept':
            c = db.get(Concept, h.id)
            lines.append(f'概念 {c.name}（{c.display_name}）: {c.description}')
            for a in db.scalars(select(Attribute).where(Attribute.concept_id == h.id).limit(8)).all():
                lines.append(f'  属性 {a.name} ({a.dtype}): {a.description}')
            for m in db.scalars(select(Metric).where(Metric.concept_id == h.id)).all():
                lines.append(f'  指标 {m.name}: {m.description} SQL: {m.sql_text}')
            mp = db.scalar(select(Mapping).where(Mapping.subject_type == 'concept', Mapping.subject_id == h.id))
            if mp:
                lines.append(f'  来源表: {mp.locator.get("table")}')
        elif h.type == 'instance':
            lines.append(f'实例 {h.name}: {h.description}')
    return '\n'.join(lines)


def answer_eval(db, gw, items):
    rows = []
    for it in items:
        did = _domain_id(db, it['domain'])
        ctx = _build_context(db, it['question'], did)
        with_ans = gw.chat([{'role': 'system', 'content': '你是企业知识助手。仅依据提供的本体上下文回答，简洁准确。'},
                            {'role': 'user', 'content': f'上下文:\n{ctx}\n\n问题: {it["question"]}'}], max_tokens=300, think=False)
        without_ans = gw.chat([{'role': 'system', 'content': '你是企业知识助手。简洁回答。'},
                               {'role': 'user', 'content': it['question']}], max_tokens=300, think=False)
        judge = (f'问题: {it["question"]}\n标准答案要点: {it["gold"]}\n回答A: {with_ans}\n回答B: {without_ans}\n'
                 '分别判断A/B是否命中标准答案要点。只输出JSON {"A":0或1,"B":0或1,"reason":"一句话"}')
        j = _parse(gw.chat([{'role': 'system', 'content': '你是评测裁判。'}, {'role': 'user', 'content': judge}], max_tokens=200, think=False)) or {}
        rows.append({'question': it['question'], 'with_ontology': with_ans[:200], 'without_ontology': without_ans[:200],
                     'score_with': j.get('A', 0), 'score_without': j.get('B', 0), 'reason': j.get('reason', '')})
    wa = sum(r['score_with'] for r in rows) / len(rows) if rows else 0
    wo = sum(r['score_without'] for r in rows) / len(rows) if rows else 0
    return {'with_accuracy': round(wa, 3), 'without_accuracy': round(wo, 3), 'lift': round(wa - wo, 3), 'items': rows}

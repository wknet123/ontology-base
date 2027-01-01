from fastapi import APIRouter, Depends
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session
from ontology_metamodel import Concept, Domain, Relationship, Alignment, Instance
from ..db import get_db
from ..auth import require_token
from ..services.disconnect import disconnected_sets

router = APIRouter(prefix='/api/v1/graph', tags=['graph'], dependencies=[Depends(require_token)])


@router.get('')
def graph(domain_id: str | None = None, include_alignments: bool = True, db: Session = Depends(get_db)):
    cstmt = select(Concept)
    if domain_id:
        cstmt = cstmt.where(Concept.domain_id == domain_id)
    concepts = db.scalars(cstmt.limit(300)).all()
    cids = {c.id for c in concepts}
    doms = {d.id: d.name for d in db.scalars(select(Domain)).all()}
    counts = {cid: n for cid, n in db.execute(select(Instance.concept_id, func.count()).group_by(Instance.concept_id)).all()}
    _, disc_concepts, _, _ = disconnected_sets(db)

    def node(c):
        return {'id': c.id, 'label': c.display_name or c.name, 'name': c.name, 'domain': doms.get(c.domain_id),
                'cert_state': c.cert_state, 'instances': counts.get(c.id, 0), 'disconnected': c.id in disc_concepts}

    nodes = [node(c) for c in concepts]
    rels = db.scalars(select(Relationship).where(Relationship.from_concept.in_(cids), Relationship.to_concept.in_(cids))).all()
    edges = [{'source': r.from_concept, 'target': r.to_concept, 'kind': r.kind, 'type': 'relationship', 'validated': r.validated, 'disconnected': r.from_concept in disc_concepts or r.to_concept in disc_concepts} for r in rels]
    if include_alignments:
        als = db.scalars(select(Alignment).where(or_(Alignment.left_concept.in_(cids), Alignment.right_concept.in_(cids)))).all()
        for a in als:
            for cid in (a.left_concept, a.right_concept):
                if cid not in cids:
                    c = db.get(Concept, cid)
                    if c:
                        nodes.append(node(c)); cids.add(cid)
            edges.append({'source': a.left_concept, 'target': a.right_concept, 'kind': a.kind, 'type': 'alignment', 'cert_state': a.cert_state, 'disconnected': a.left_concept in disc_concepts or a.right_concept in disc_concepts})
    return {'nodes': nodes, 'edges': edges}

from sqlalchemy import select
from ontology_metamodel import Concept, Attribute, Relationship, LightOntology
from light_ontology import load_yaml, LightOntology as LO


def save_light_ontology(db, domain_id: str, yaml_text: str, name: str = 'default') -> LightOntology:
    lo = load_yaml(yaml_text)
    row = db.scalar(select(LightOntology).where(LightOntology.domain_id == domain_id, LightOntology.name == name))
    if row:
        row.yaml_text = yaml_text; row.version += 1; row.schema_json = lo.model_dump()
    else:
        row = LightOntology(domain_id=domain_id, name=name, yaml_text=yaml_text, schema_json=lo.model_dump())
        db.add(row)
    db.flush()
    return row


def get_light_ontology(db, domain_id: str, name: str = 'default') -> LO | None:
    row = db.scalar(select(LightOntology).where(LightOntology.domain_id == domain_id, LightOntology.name == name))
    return load_yaml(row.yaml_text) if row else None


def ensure_ontology(db, gw, domain_id: str, lo: LO) -> dict:
    type_map: dict = {}
    for e in lo.entity_types:
        c = db.scalar(select(Concept).where(Concept.domain_id == domain_id, Concept.name == e.name))
        if not c:
            c = Concept(domain_id=domain_id, name=e.name, display_name=e.display_name,
                        description=e.description, synonyms=e.synonyms, gen_status='auto')
            db.add(c); db.flush()
            try:
                c.embedding = gw.embed([f'{e.name} {e.display_name} {e.description}'])[0]
            except Exception:
                pass
        type_map[e.name] = c.id
        for a in e.attributes:
            if not db.scalar(select(Attribute).where(Attribute.concept_id == c.id, Attribute.name == a.name)):
                db.add(Attribute(concept_id=c.id, name=a.name, dtype=a.type, description=a.description))
    for r in lo.relation_types:
        f = type_map.get(r.from_); t = type_map.get(r.to)
        if f and t and not db.scalar(select(Relationship).where(Relationship.from_concept == f, Relationship.to_concept == t, Relationship.kind == r.name)):
            db.add(Relationship(from_concept=f, to_concept=t, kind=r.name, description=r.description))
    db.flush()
    return type_map

"""Light ontology (knowledge-base style): YAML load + JSON Schema validation + prompt context."""
import yaml
import jsonschema
from pydantic import BaseModel, Field, ConfigDict


class AttributeDef(BaseModel):
    name: str
    type: str = 'string'
    required: bool = False
    description: str = ''
    values: list[str] = []


class EntityType(BaseModel):
    name: str
    display_name: str = ''
    description: str = ''
    synonyms: list[str] = []
    attributes: list[AttributeDef] = []
    identity_attributes: list[str] = []
    extraction_hint: str = ''


class RelationType(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    name: str
    from_: str = Field(alias='from')
    to: str
    cardinality: str = 'many_to_many'
    description: str = ''


class LightOntology(BaseModel):
    domain: str
    version: int = 1
    entity_types: list[EntityType] = []
    relation_types: list[RelationType] = []


def load_yaml(text: str) -> LightOntology:
    return LightOntology.model_validate(yaml.safe_load(text))


def extraction_schema(lo: LightOntology) -> dict:
    return {
        'type': 'object',
        'required': ['entities'],
        'properties': {
            'entities': {'type': 'array', 'items': {
                'type': 'object',
                'required': ['type', 'natural_key', 'attributes'],
                'properties': {
                    'type': {'enum': [e.name for e in lo.entity_types]},
                    'natural_key': {'type': 'string'},
                    'confidence': {'type': 'number'},
                    'attributes': {'type': 'object'},
                    'evidence': {'type': 'object'},
                },
            }},
            'relations': {'type': 'array', 'items': {
                'type': 'object',
                'required': ['type', 'from_key', 'to_key'],
                'properties': {
                    'type': {'enum': [r.name for r in lo.relation_types]},
                    'from_key': {'type': 'string'},
                    'to_key': {'type': 'string'},
                },
            }},
        },
    }


def validate_extraction(data: dict, lo: LightOntology) -> None:
    jsonschema.validate(data, extraction_schema(lo))


def prompt_context(lo: LightOntology) -> str:
    lines = ['实体类型：']
    for e in lo.entity_types:
        attrs = '; '.join(f'{a.name}({a.type}{",必填" if a.required else ""}{",枚举:"+"/".join(a.values) if a.values else ""}): {a.description}' for a in e.attributes)
        lines.append(f'- {e.name}（{e.display_name}）: {e.description} 同义词:{"/".join(e.synonyms)}')
        lines.append(f'  属性: {attrs}')
        if e.extraction_hint:
            lines.append(f'  抽取提示: {e.extraction_hint}')
    if lo.relation_types:
        lines.append('关系类型：')
        for r in lo.relation_types:
            lines.append(f'- {r.name}: {r.from_} → {r.to} {r.description}')
    return '\n'.join(lines)

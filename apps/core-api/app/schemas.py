from typing import Any
from pydantic import BaseModel, ConfigDict


class DomainCreate(BaseModel):
    name: str
    display_name: str = ''
    description: str = ''


class DomainRead(DomainCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str


class SourceCreate(BaseModel):
    kind: str
    name: str
    domain_id: str | None = None
    config: dict[str, Any] = {}


class SourceRead(SourceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: str
    ingested: bool = False
    documents: int = 0
    catalog_tables: int = 0


class ConceptCreate(BaseModel):
    domain_id: str
    name: str
    display_name: str = ''
    description: str = ''
    synonyms: list[str] = []


class ConceptRead(ConceptCreate):
    model_config = ConfigDict(from_attributes=True)
    id: str
    cert_state: str
    gen_status: str
    version: int


class SearchRequest(BaseModel):
    query: str
    mode: str = 'domain'  # domain / source / cross_domain
    domains: list[str] = []
    sources: list[str] = []
    top_k: int = 10
    certified_only: bool = False
    layers: list[str] = []
    rerank: bool = True
    pipeline: str = 'hybrid'  # keyword / vector / hybrid
    include_disconnected: bool = True


class SearchHit(BaseModel):
    id: str
    type: str
    name: str
    display_name: str = ''
    description: str = ''
    domain_id: str | None = None
    domain_name: str | None = None
    cert_state: str = 'draft'
    score: float = 0.0
    extra: dict = {}
    title: str = ''
    content: str = ''
    highlighted: str = ''
    source_name: str | None = None
    source_kind: str | None = None
    location: str = ''
    citation: str = ''
    attributes: list = []
    evidence: list = []


class SearchResponse(BaseModel):
    query: str
    mode: str
    hits: list[SearchHit]
    expanded_terms: list[str] = []
    groups: list = []

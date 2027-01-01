"""Unified ontology metamodel (M0 subset of DESIGN.md §6.2)."""
import uuid
from datetime import datetime

from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, ForeignKey, func
from pgvector.sqlalchemy import HALFVEC
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def _uuid() -> str:
    return str(uuid.uuid4())


EMBED_DIM = 2048


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Domain(Base, TimestampMixin):
    __tablename__ = "domain"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(256), default="")
    description: Mapped[str] = mapped_column(Text, default="")


class Source(Base, TimestampMixin):
    __tablename__ = "source"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    kind: Mapped[str] = mapped_column(String(32), index=True)  # upload/api/database/feishu_drive
    domain_id: Mapped[str | None] = mapped_column(ForeignKey("domain.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(256))
    config: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="active")
    sync_cursor: Mapped[dict] = mapped_column(JSONB, default=dict)


class Concept(Base, TimestampMixin):
    __tablename__ = "concept"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    domain_id: Mapped[str] = mapped_column(ForeignKey("domain.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(256), index=True)
    display_name: Mapped[str] = mapped_column(String(256), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    synonyms: Mapped[list] = mapped_column(JSONB, default=list)
    gen_status: Mapped[str] = mapped_column(String(32), default="draft")
    cert_state: Mapped[str] = mapped_column(String(32), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    embedding: Mapped[list | None] = mapped_column(HALFVEC(EMBED_DIM), nullable=True)


class Attribute(Base, TimestampMixin):
    __tablename__ = "attribute"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(256))
    dtype: Mapped[str] = mapped_column(String(64), default="string")
    description: Mapped[str] = mapped_column(Text, default="")
    cert_state: Mapped[str] = mapped_column(String(32), default="draft")


class Relationship(Base, TimestampMixin):
    __tablename__ = "relationship"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    from_concept: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    to_concept: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(64), default="related")
    description: Mapped[str] = mapped_column(Text, default="")
    join_path: Mapped[dict] = mapped_column(JSONB, default=dict)
    validated: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    cert_state: Mapped[str] = mapped_column(String(32), default="draft")


class Metric(Base, TimestampMixin):
    __tablename__ = "metric"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(Text, default="")
    sql_text: Mapped[str] = mapped_column(Text, default="")
    rule: Mapped[dict] = mapped_column(JSONB, default=dict)
    cert_state: Mapped[str] = mapped_column(String(32), default="draft")


class Mapping(Base, TimestampMixin):
    __tablename__ = "mapping"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    subject_type: Mapped[str] = mapped_column(String(32))  # concept/attribute/relationship/metric
    subject_id: Mapped[str] = mapped_column(String(36), index=True)
    source_id: Mapped[str] = mapped_column(ForeignKey("source.id", ondelete="CASCADE"), index=True)
    locator: Mapped[dict] = mapped_column(JSONB, default=dict)  # table/column or doc/field


class Instance(Base, TimestampMixin):
    __tablename__ = "instance"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    natural_key: Mapped[str] = mapped_column(String(512), default="")
    attrs: Mapped[dict] = mapped_column(JSONB, default=dict)
    ontology_version: Mapped[int] = mapped_column(Integer, default=1)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    embedding: Mapped[list | None] = mapped_column(HALFVEC(EMBED_DIM), nullable=True)


class Chunk(Base, TimestampMixin):
    __tablename__ = "chunk"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("document.id", ondelete="CASCADE"), index=True)
    seq: Mapped[int] = mapped_column(Integer, default=0)
    text: Mapped[str] = mapped_column(Text, default="")
    heading_path: Mapped[str] = mapped_column(String(512), default="")
    page: Mapped[int] = mapped_column(Integer, default=0)
    embedding: Mapped[list | None] = mapped_column(HALFVEC(EMBED_DIM), nullable=True)


class Document(Base, TimestampMixin):
    __tablename__ = "document"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_id: Mapped[str] = mapped_column(ForeignKey("source.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(512), default="")
    raw_uri: Mapped[str] = mapped_column(String(1024), default="")
    hash: Mapped[str] = mapped_column(String(128), default="")
    external_id: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    parsed: Mapped[dict] = mapped_column(JSONB, default=dict)


class Evidence(Base, TimestampMixin):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    instance_id: Mapped[str] = mapped_column(ForeignKey("instance.id", ondelete="CASCADE"), index=True)
    attr_name: Mapped[str] = mapped_column(String(256), default="")
    chunk_id: Mapped[str | None] = mapped_column(ForeignKey("chunk.id", ondelete="SET NULL"), nullable=True)
    span_start: Mapped[int] = mapped_column(Integer, default=0)
    span_end: Mapped[int] = mapped_column(Integer, default=0)
    score: Mapped[float] = mapped_column(Float, default=0.0)


class Alignment(Base, TimestampMixin):
    __tablename__ = "alignment"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    left_concept: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    right_concept: Mapped[str] = mapped_column(ForeignKey("concept.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(32), default="related")  # equivalent/broader/narrower/related
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    basis: Mapped[str] = mapped_column(Text, default="")
    cert_state: Mapped[str] = mapped_column(String(32), default="draft")


class Certification(Base, TimestampMixin):
    __tablename__ = "certification"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    subject_type: Mapped[str] = mapped_column(String(32))
    subject_id: Mapped[str] = mapped_column(String(36), index=True)
    state: Mapped[str] = mapped_column(String(32))
    actor: Mapped[str] = mapped_column(String(256), default="")
    note: Mapped[str] = mapped_column(Text, default="")


class CatalogTable(Base, TimestampMixin):
    __tablename__ = "catalog_table"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_id: Mapped[str] = mapped_column(ForeignKey("source.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(256))
    schema: Mapped[str] = mapped_column(String(128), default="public")
    description: Mapped[str] = mapped_column(Text, default="")
    row_count: Mapped[int] = mapped_column(Integer, default=0)


class CatalogColumn(Base, TimestampMixin):
    __tablename__ = "catalog_column"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    table_id: Mapped[str] = mapped_column(ForeignKey("catalog_table.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(256))
    dtype: Mapped[str] = mapped_column(String(128), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    nullable: Mapped[bool] = mapped_column(Boolean, default=True)


class IngestJob(Base, TimestampMixin):
    __tablename__ = "ingest_job"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    source_id: Mapped[str | None] = mapped_column(ForeignKey("source.id", ondelete="SET NULL"), nullable=True)
    kind: Mapped[str] = mapped_column(String(32), default="sync")
    state: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    stats: Mapped[dict] = mapped_column(JSONB, default=dict)
    error: Mapped[str] = mapped_column(Text, default="")


class ApiToken(Base, TimestampMixin):
    __tablename__ = "api_token"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(256))
    hashed_secret: Mapped[str] = mapped_column(String(256))
    scopes: Mapped[list] = mapped_column(JSONB, default=list)
    domain_acl: Mapped[list] = mapped_column(JSONB, default=list)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SemanticRule(Base, TimestampMixin):
    __tablename__ = "semantic_rule"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    domain_id: Mapped[str | None] = mapped_column(ForeignKey("domain.id", ondelete="CASCADE"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(256))
    category: Mapped[str] = mapped_column(String(64), default="general")
    rule_text: Mapped[str] = mapped_column(Text, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class LightOntology(Base, TimestampMixin):
    __tablename__ = "light_ontology"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    domain_id: Mapped[str] = mapped_column(ForeignKey("domain.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(256), default="default")
    version: Mapped[int] = mapped_column(Integer, default=1)
    yaml_text: Mapped[str] = mapped_column(Text, default="")
    schema_json: Mapped[dict] = mapped_column(JSONB, default=dict)


class InstanceRelation(Base, TimestampMixin):
    __tablename__ = "instance_relation"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    from_instance: Mapped[str] = mapped_column(ForeignKey("instance.id", ondelete="CASCADE"), index=True)
    to_instance: Mapped[str] = mapped_column(ForeignKey("instance.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(64), default="related")
    chunk_id: Mapped[str | None] = mapped_column(ForeignKey("chunk.id", ondelete="SET NULL"), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)


def init_schema(engine) -> None:
    """Create extension + tables, then idempotent upgrades for pre-existing M0 tables."""
    from sqlalchemy import text
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
    stmts = [
        f"ALTER TABLE concept ADD COLUMN IF NOT EXISTS embedding halfvec({EMBED_DIM})",
        f"ALTER TABLE chunk ADD COLUMN IF NOT EXISTS embedding halfvec({EMBED_DIM})",
        f"ALTER TABLE instance ADD COLUMN IF NOT EXISTS embedding halfvec({EMBED_DIM})",
        "ALTER TABLE document ADD COLUMN IF NOT EXISTS external_id VARCHAR(256)",
        "ALTER TABLE catalog_table ADD COLUMN IF NOT EXISTS schema VARCHAR(128) DEFAULT 'public'",
        "CREATE INDEX IF NOT EXISTS ix_document_external_id ON document (external_id)",
        "CREATE INDEX IF NOT EXISTS ix_concept_embedding ON concept USING hnsw (embedding halfvec_cosine_ops)",
        "CREATE INDEX IF NOT EXISTS ix_chunk_embedding ON chunk USING hnsw (embedding halfvec_cosine_ops)",
        "CREATE INDEX IF NOT EXISTS ix_instance_embedding ON instance USING hnsw (embedding halfvec_cosine_ops)",
    ]
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))

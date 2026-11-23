import enum
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from reconx.core.database.base import BaseModel


class EntityTypeEnum(str, enum.Enum):
    DOMAIN = "DOMAIN"
    SUBDOMAIN = "SUBDOMAIN"
    IP = "IP"
    CIDR = "CIDR"
    HOST = "HOST"
    PORT = "PORT"
    SERVICE = "SERVICE"
    TECHNOLOGY = "TECHNOLOGY"
    ENDPOINT = "ENDPOINT"
    URL = "URL"
    PARAMETER = "PARAMETER"
    FINDING = "FINDING"
    EVIDENCE = "EVIDENCE"


class RelationshipTypeEnum(str, enum.Enum):
    RESOLVES_TO = "RESOLVES_TO"
    HOSTS = "HOSTS"
    RUNS_SERVICE = "RUNS_SERVICE"
    EXPOSES = "EXPOSES"
    REDIRECTS_TO = "REDIRECTS_TO"
    USES_TECHNOLOGY = "USES_TECHNOLOGY"
    DISCOVERED_BY = "DISCOVERED_BY"
    AFFECTED_BY = "AFFECTED_BY"
    SUPPORTED_BY_EVIDENCE = "SUPPORTED_BY_EVIDENCE"
    PARENT_OF = "PARENT_OF"
    SUBDOMAIN_OF = "SUBDOMAIN_OF"
    CO_HOSTED_ON = "CO_HOSTED_ON"


class ConfidenceLevelEnum(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFERRED = "INFERRED"


class AttackSurfaceNode(BaseModel):
    __tablename__ = "attack_surface_nodes"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="default-tenant", server_default="default-tenant", index=True)
    canonical_id: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    canonical_value: Mapped[str] = mapped_column(String(2048), nullable=False)
    scope: Mapped[str] = mapped_column(String(64), nullable=False, default="IN_SCOPE", server_default="IN_SCOPE", index=True)
    confidence_level: Mapped[str] = mapped_column(String(32), nullable=False, default="LOW", server_default="LOW", index=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5, server_default="0.5")
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")

    outgoing_edges: Mapped[list["AttackSurfaceEdge"]] = relationship(
        "AttackSurfaceEdge",
        foreign_keys="[AttackSurfaceEdge.source_id]",
        back_populates="source_node",
        cascade="all, delete-orphan",
    )
    incoming_edges: Mapped[list["AttackSurfaceEdge"]] = relationship(
        "AttackSurfaceEdge",
        foreign_keys="[AttackSurfaceEdge.target_id]",
        back_populates="target_node",
        cascade="all, delete-orphan",
    )
    evidence_links: Mapped[list["AttackSurfaceEvidenceLink"]] = relationship(
        "AttackSurfaceEvidenceLink",
        foreign_keys="[AttackSurfaceEvidenceLink.node_id]",
        back_populates="node",
        cascade="all, delete-orphan",
    )


class AttackSurfaceEdge(BaseModel):
    __tablename__ = "attack_surface_edges"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="default-tenant", server_default="default-tenant", index=True)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("attack_surface_nodes.id", ondelete="CASCADE"), nullable=False, index=True)
    target_id: Mapped[str] = mapped_column(String(36), ForeignKey("attack_surface_nodes.id", ondelete="CASCADE"), nullable=False, index=True)
    relationship_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=1.0, server_default="1.0")
    source_system: Mapped[str] = mapped_column(String(64), nullable=False, default="FUSION", server_default="FUSION")
    identity_context: Mapped[str] = mapped_column(String(64), nullable=False, default="anonymous", server_default="anonymous", index=True)
    state_context: Mapped[str] = mapped_column(String(64), nullable=False, default="anonymous", server_default="anonymous", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")

    source_node: Mapped["AttackSurfaceNode"] = relationship(
        "AttackSurfaceNode", foreign_keys=[source_id], back_populates="outgoing_edges"
    )
    target_node: Mapped["AttackSurfaceNode"] = relationship(
        "AttackSurfaceNode", foreign_keys=[target_id], back_populates="incoming_edges"
    )
    evidence_links: Mapped[list["AttackSurfaceEvidenceLink"]] = relationship(
        "AttackSurfaceEvidenceLink",
        foreign_keys="[AttackSurfaceEvidenceLink.edge_id]",
        back_populates="edge",
        cascade="all, delete-orphan",
    )


class AttackSurfaceSnapshot(BaseModel):
    __tablename__ = "attack_surface_snapshots"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="default-tenant", server_default="default-tenant", index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    nodes_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    edges_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")


class AttackSurfaceEvidenceLink(BaseModel):
    __tablename__ = "attack_surface_evidence_links"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    node_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("attack_surface_nodes.id", ondelete="CASCADE"), nullable=True, index=True)
    edge_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("attack_surface_edges.id", ondelete="CASCADE"), nullable=True, index=True)
    evidence_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    source_system: Mapped[str] = mapped_column(String(64), nullable=False)
    strength: Mapped[str] = mapped_column(String(32), nullable=False, default="OBSERVED", server_default="OBSERVED")
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")

    node: Mapped[Optional["AttackSurfaceNode"]] = relationship("AttackSurfaceNode", back_populates="evidence_links")
    edge: Mapped[Optional["AttackSurfaceEdge"]] = relationship("AttackSurfaceEdge", back_populates="evidence_links")


class AttackSurfaceCandidate(BaseModel):
    __tablename__ = "attack_surface_candidates"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tenant_id: Mapped[str] = mapped_column(String(64), nullable=False, default="default-tenant", server_default="default-tenant", index=True)
    candidate_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CANDIDATE", server_default="CANDIDATE", index=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="INFO", server_default="INFO")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5, server_default="0.5")
    correlation_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")


class UnifiedObservationRecord(BaseModel):
    """Authoritative time-aware, source-aware fact observed about an asset."""
    __tablename__ = "unified_observations"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    asset_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    canonical_id: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    observation_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    observed_value: Mapped[str] = mapped_column(String(2048), nullable=False)
    attributes_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}", server_default="{}")
    source_tool_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_tool_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    source_adapter_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    execution_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    confidence: Mapped[str] = mapped_column(String(32), default="CONFIRMED", server_default="CONFIRMED", index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0, server_default="1.0")
    evidence_ref: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", server_default="{}")


class UnifiedProvenanceRecord(BaseModel):
    """Complete, immutable lineage and provenance specification for an intelligence record."""
    __tablename__ = "unified_provenances"

    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    observation_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    asset_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    source_tool: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_tool_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    adapter_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    execution_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    collection_method: Mapped[str] = mapped_column(String(64), default="DIRECT_ADAPTER_EXECUTION", server_default="DIRECT_ADAPTER_EXECUTION")
    target_scope: Mapped[str] = mapped_column(String(255), default="IN_SCOPE", server_default="IN_SCOPE")
    parameter_fingerprint: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    raw_evidence_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_evidence_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)


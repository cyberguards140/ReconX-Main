"""Stage 29 Virtual Host Intelligence tables

Revision ID: p400_20
Revises: p400_19
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_20"
down_revision: Union[str, Sequence[str], None] = "p400_19"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "vhost_sessions" not in existing:
        op.create_table(
            "vhost_sessions",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("discovery_mode", sa.String(length=64), nullable=False, server_default='comprehensive'),
            sa.Column("status", sa.String(length=32), nullable=False, server_default='pending'),
            sa.Column("candidates_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("probed_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("distinct_vhosts_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("shared_ip_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("cdn_fronted_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("duration_seconds", sa.Float(), nullable=False, server_default='0.0'),
            sa.Column("config_json", sa.Text(), nullable=True),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
            sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_vhost_sessions_target", "vhost_sessions", ['target'], unique=False)
        op.create_index("ix_vhost_sessions_status", "vhost_sessions", ['status'], unique=False)
    if "vhost_candidates" not in existing:
        op.create_table(
            "vhost_candidates",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("source", sa.String(length=64), nullable=False, server_default='manual_input'),
            sa.Column("in_scope", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("ip_target", sa.String(length=128), nullable=True),
            sa.Column("target_port", sa.Integer(), nullable=False, server_default='80'),
            sa.Column("scheme", sa.String(length=16), nullable=False, server_default='http'),
            sa.Column("metadata_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_vhost_candidates_session", "vhost_candidates", ['session_id'], unique=False)
        op.create_index("ix_vhost_candidates_hostname", "vhost_candidates", ['hostname'], unique=False)
    if "vhost_observations" not in existing:
        op.create_table(
            "vhost_observations",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("candidate_hostname", sa.String(length=255), nullable=False),
            sa.Column("target_ip", sa.String(length=128), nullable=False),
            sa.Column("target_port", sa.Integer(), nullable=False, server_default='80'),
            sa.Column("scheme", sa.String(length=16), nullable=False, server_default='http'),
            sa.Column("source", sa.String(length=64), nullable=False, server_default='manual_input'),
            sa.Column("classification", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='0.0'),
            sa.Column("is_distinct_vhost", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("status_code", sa.Integer(), nullable=True),
            sa.Column("content_length", sa.Integer(), nullable=True),
            sa.Column("title", sa.String(length=255), nullable=True),
            sa.Column("body_sha256", sa.String(length=64), nullable=True),
            sa.Column("sni_status", sa.String(length=64), nullable=True),
            sa.Column("cert_subject", sa.String(length=255), nullable=True),
            sa.Column("similarity_score", sa.Float(), nullable=True),
            sa.Column("comparison_status", sa.String(length=64), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_vhost_obs_session", "vhost_observations", ['session_id'], unique=False)
        op.create_index("ix_vhost_obs_candidate", "vhost_observations", ['candidate_hostname'], unique=False)
        op.create_index("ix_vhost_obs_target_ip", "vhost_observations", ['target_ip'], unique=False)
        op.create_index("ix_vhost_obs_classification", "vhost_observations", ['classification'], unique=False)
    if "vhost_relationships" not in existing:
        op.create_table(
            "vhost_relationships",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target_ip", sa.String(length=128), nullable=False),
            sa.Column("target_port", sa.Integer(), nullable=False, server_default='80'),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("relationship_type", sa.String(length=64), nullable=False),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("evidence_json", sa.Text(), nullable=True),
            sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_vhost_rels_session", "vhost_relationships", ['session_id'], unique=False)
        op.create_index("ix_vhost_rels_target_ip", "vhost_relationships", ['target_ip'], unique=False)
        op.create_index("ix_vhost_rels_hostname", "vhost_relationships", ['hostname'], unique=False)
        op.create_index("ix_vhost_rels_type", "vhost_relationships", ['relationship_type'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "vhost_relationships" in existing:
        op.drop_table("vhost_relationships")
    if "vhost_observations" in existing:
        op.drop_table("vhost_observations")
    if "vhost_candidates" in existing:
        op.drop_table("vhost_candidates")
    if "vhost_sessions" in existing:
        op.drop_table("vhost_sessions")

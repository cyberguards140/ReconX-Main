"""Stage 28 Content Discovery tables

Revision ID: p400_19
Revises: p400_18
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_19"
down_revision: Union[str, Sequence[str], None] = "p400_18"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "content_discovery_sessions" not in existing:
        op.create_table(
            "content_discovery_sessions",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("discovery_mode", sa.String(length=64), nullable=False, server_default='directory'),
            sa.Column("status", sa.String(length=32), nullable=False, server_default='running'),
            sa.Column("candidates_generated", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("requests_sent", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("resources_discovered", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("soft_404_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("wildcard_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("wildcard_confidence", sa.String(length=64), nullable=False, server_default='no_wildcard'),
            sa.Column("duration_seconds", sa.Float(), nullable=False, server_default='0.0'),
            sa.Column("config_json", sa.Text(), nullable=True),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
            sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_content_sessions_target", "content_discovery_sessions", ['target'], unique=False)
        op.create_index("ix_content_sessions_status", "content_discovery_sessions", ['status'], unique=False)
    if "content_resources" not in existing:
        op.create_table(
            "content_resources",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("canonical_url", sa.Text(), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("path", sa.Text(), nullable=False),
            sa.Column("depth", sa.Integer(), nullable=False, server_default='1'),
            sa.Column("is_directory", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("file_extension", sa.String(length=32), nullable=True),
            sa.Column("resource_category", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("status_code", sa.Integer(), nullable=False),
            sa.Column("content_length", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("content_type", sa.String(length=128), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("observation_count", sa.Integer(), nullable=False, server_default='1'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_content_res_session", "content_resources", ['session_id'], unique=False)
        op.create_index("ix_content_res_hostname", "content_resources", ['hostname'], unique=False)
        op.create_index("ix_content_res_category", "content_resources", ['resource_category'], unique=False)
    if "content_observations" not in existing:
        op.create_table(
            "content_observations",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("requested_url", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("path", sa.Text(), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("http_method", sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column("status_code", sa.Integer(), nullable=False),
            sa.Column("classification", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("resource_category", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("content_length", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("content_type", sa.String(length=128), nullable=True),
            sa.Column("response_duration_ms", sa.Float(), nullable=False, server_default='0.0'),
            sa.Column("is_soft_404", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("is_wildcard", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("fingerprint_json", sa.Text(), nullable=True),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_content_obs_session", "content_observations", ['session_id'], unique=False)
        op.create_index("ix_content_obs_status", "content_observations", ['status_code'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "content_observations" in existing:
        op.drop_table("content_observations")
    if "content_resources" in existing:
        op.drop_table("content_resources")
    if "content_discovery_sessions" in existing:
        op.drop_table("content_discovery_sessions")

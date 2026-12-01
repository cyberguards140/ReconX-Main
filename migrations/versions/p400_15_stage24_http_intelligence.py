"""Stage 24 HTTP Intelligence tables

Revision ID: p400_15
Revises: p400_14
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_15"
down_revision: Union[str, Sequence[str], None] = "p400_14"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "http_response_observations" not in existing:
        op.create_table(
            "http_response_observations",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("requested_url", sa.Text(), nullable=False),
            sa.Column("final_url", sa.Text(), nullable=False),
            sa.Column("method", sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column("status_code", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("reason_phrase", sa.String(length=64), nullable=False, server_default=''),
            sa.Column("response_category", sa.String(length=64), nullable=False),
            sa.Column("duration_ms", sa.Float(), nullable=False, server_default='0.0'),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("content_type_declared", sa.String(length=255), nullable=True),
            sa.Column("content_type_detected", sa.String(length=64), nullable=True),
            sa.Column("headers_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("cookies_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("technologies_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("redirect_chain_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("body_metadata_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("fingerprint_id", sa.String(length=64), nullable=True),
            sa.Column("is_error", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_http_obs_target", "http_response_observations", ['target'], unique=False)
        op.create_index("ix_http_obs_status", "http_response_observations", ['status_code'], unique=False)
        op.create_index("ix_http_obs_cat", "http_response_observations", ['response_category'], unique=False)
        op.create_index("ix_http_obs_fp", "http_response_observations", ['fingerprint_id'], unique=False)
        op.create_index("ix_http_obs_created", "http_response_observations", ['created_at'], unique=False)
    if "http_historical_snapshots" not in existing:
        op.create_table(
            "http_historical_snapshots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("observation_id", sa.String(length=64), nullable=False),
            sa.Column("fingerprint_id", sa.String(length=64), nullable=False),
            sa.Column("status_code", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("server_banner", sa.String(length=255), nullable=True),
            sa.Column("technologies_summary", sa.Text(), nullable=False, server_default=''),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_http_hist_target", "http_historical_snapshots", ['target'], unique=False)
        op.create_index("ix_http_hist_fp", "http_historical_snapshots", ['fingerprint_id'], unique=False)
        op.create_index("ix_http_hist_recorded", "http_historical_snapshots", ['recorded_at'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "http_historical_snapshots" in existing:
        op.drop_table("http_historical_snapshots")
    if "http_response_observations" in existing:
        op.drop_table("http_response_observations")

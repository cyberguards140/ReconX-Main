"""Stage 27 Historical URL Discovery, Web Archive Intelligence & Temporal Resource Reconstruction tables

Revision ID: p400_18
Revises: p400_17
Create Date: 2026-11-21 16:30:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "p400_18"
down_revision: Union[str, Sequence[str], None] = "p400_17"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    # 1. historical_sources
    if "historical_sources" not in existing_tables:
        op.create_table(
            "historical_sources",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("name", sa.String(length=128), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="web_archive"),
            sa.Column("endpoint", sa.Text(), nullable=False),
            sa.Column("health_status", sa.String(length=32), nullable=False, server_default="operational"),
            sa.Column("rate_limit_desc", sa.String(length=255), nullable=True),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("last_successful_query", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_failure_reason", sa.Text(), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )

    # 2. historical_urls
    if "historical_urls" not in existing_tables:
        op.create_table(
            "historical_urls",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("canonical_hash", sa.String(length=64), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("path", sa.Text(), nullable=False),
            sa.Column("resource_category", sa.String(length=64), nullable=False, server_default="unknown"),
            sa.Column("first_observed", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_observed", sa.DateTime(timezone=True), nullable=False),
            sa.Column("total_observations", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("distinct_captures", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_redirect", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_hist_urls_session", "historical_urls", ["session_id"])
        op.create_index("ix_hist_urls_target", "historical_urls", ["target"])
        op.create_index("ix_hist_urls_canonical", "historical_urls", ["canonical_hash"])
        op.create_index("ix_hist_urls_category", "historical_urls", ["resource_category"])
        op.create_index("ix_hist_urls_created_at", "historical_urls", ["created_at"])

    # 3. historical_observations
    if "historical_observations" not in existing_tables:
        op.create_table(
            "historical_observations",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("url_id", sa.String(length=64), nullable=False),
            sa.Column("canonical_hash", sa.String(length=64), nullable=False),
            sa.Column("source_id", sa.String(length=64), nullable=False),
            sa.Column("capture_timestamp", sa.DateTime(timezone=True), nullable=True),
            sa.Column("raw_timestamp", sa.String(length=32), nullable=True),
            sa.Column("http_status", sa.Integer(), nullable=True),
            sa.Column("mime_type", sa.String(length=128), nullable=True),
            sa.Column("content_digest", sa.String(length=128), nullable=True),
            sa.Column("content_length", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_hist_obs_session", "historical_observations", ["session_id"])
        op.create_index("ix_hist_obs_canonical", "historical_observations", ["canonical_hash"])
        op.create_index("ix_hist_obs_source", "historical_observations", ["source_id"])

    # 4. historical_query_parameters
    if "historical_query_parameters" not in existing_tables:
        op.create_table(
            "historical_query_parameters",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("param_name", sa.String(length=128), nullable=False),
            sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("example_value", sa.String(length=255), nullable=True),
            sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_hist_params_session", "historical_query_parameters", ["session_id"])
        op.create_index("ix_hist_params_name", "historical_query_parameters", ["param_name"])

    # 5. historical_snapshots
    if "historical_snapshots" not in existing_tables:
        op.create_table(
            "historical_snapshots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("snapshot_data", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_hist_snapshots_session", "historical_snapshots", ["session_id"])
        op.create_index("ix_hist_snapshots_target", "historical_snapshots", ["target"])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    if "historical_snapshots" in existing_tables:
        op.drop_table("historical_snapshots")
    if "historical_query_parameters" in existing_tables:
        op.drop_table("historical_query_parameters")
    if "historical_observations" in existing_tables:
        op.drop_table("historical_observations")
    if "historical_urls" in existing_tables:
        op.drop_table("historical_urls")
    if "historical_sources" in existing_tables:
        op.drop_table("historical_sources")

"""Stage 25 Web Crawling tables

Revision ID: p400_16
Revises: p400_15
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_16"
down_revision: Union[str, Sequence[str], None] = "p400_15"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "discovered_urls" not in existing:
        op.create_table(
            "discovered_urls",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("url", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("final_url", sa.Text(), nullable=True),
            sa.Column("status_code", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("content_type", sa.String(length=128), nullable=True),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("depth", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("parent_url", sa.Text(), nullable=True),
            sa.Column("discovery_source", sa.String(length=64), nullable=True),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("duration_ms", sa.Float(), nullable=False, server_default='0.0'),
            sa.Column("title", sa.Text(), nullable=True),
            sa.Column("hash_sha256", sa.String(length=64), nullable=True),
            sa.Column("is_internal", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("forms_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("links_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_discovered_urls_session", "discovered_urls", ['session_id'], unique=False)
        op.create_index("ix_discovered_urls_target", "discovered_urls", ['target'], unique=False)
        op.create_index("ix_discovered_urls_status", "discovered_urls", ['status_code'], unique=False)
        op.create_index("ix_discovered_urls_category", "discovered_urls", ['category'], unique=False)
    if "crawl_forms" not in existing:
        op.create_table(
            "crawl_forms",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("associated_page_url", sa.Text(), nullable=False),
            sa.Column("action", sa.Text(), nullable=False),
            sa.Column("normalized_action", sa.Text(), nullable=False),
            sa.Column("method", sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column("name", sa.String(length=128), nullable=True),
            sa.Column("inputs_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("selects_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("textareas_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("button_types_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("has_hidden", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("has_file", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_crawl_forms_session", "crawl_forms", ['session_id'], unique=False)
    if "crawl_historical_snapshots" not in existing:
        op.create_table(
            "crawl_historical_snapshots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("total_urls", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("urls_hash", sa.String(length=64), nullable=False),
            sa.Column("forms_hash", sa.String(length=64), nullable=True),
            sa.Column("categories_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_crawl_snapshots_session", "crawl_historical_snapshots", ['session_id'], unique=False)
        op.create_index("ix_crawl_snapshots_target", "crawl_historical_snapshots", ['target'], unique=False)
        op.create_index("ix_crawl_snapshots_created_at", "crawl_historical_snapshots", ['created_at'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "crawl_historical_snapshots" in existing:
        op.drop_table("crawl_historical_snapshots")
    if "crawl_forms" in existing:
        op.drop_table("crawl_forms")
    if "discovered_urls" in existing:
        op.drop_table("discovered_urls")

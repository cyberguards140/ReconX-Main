"""phase_3_web_surface_engine

Revision ID: c3d4e5f6a8b9
Revises: b2c3d4e5f6a8
Create Date: 2026-09-05 14:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a8b9"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. web_origins
    if "web_origins" not in tables:
        op.create_table(
            "web_origins",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "asset_id",
                sa.String(length=36),
                sa.ForeignKey("assets.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("scheme", sa.String(length=16), nullable=False),
            sa.Column("hostname", sa.String(length=255), nullable=False),
            sa.Column("port", sa.Integer(), nullable=False),
            sa.Column("origin", sa.String(length=512), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("project_id", "origin", name="uq_web_origins_project_origin"),
        )
        op.create_index("ix_web_origins_project_id", "web_origins", ["project_id"], unique=False)
        op.create_index("ix_web_origins_asset_id", "web_origins", ["asset_id"], unique=False)
        op.create_index("ix_web_origins_hostname", "web_origins", ["hostname"], unique=False)
        op.create_index("ix_web_origins_origin", "web_origins", ["origin"], unique=False)

    # 2. web_endpoints
    if "web_endpoints" not in tables:
        op.create_table(
            "web_endpoints",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "origin_id",
                sa.String(length=36),
                sa.ForeignKey("web_origins.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET"),
            sa.Column("path", sa.Text(), nullable=False),
            sa.Column("normalized_url", sa.Text(), nullable=False),
            sa.Column("content_type", sa.String(length=128), nullable=True),
            sa.Column("status_code", sa.Integer(), nullable=True),
            sa.Column("auth_indication", sa.String(length=64), nullable=True),
            sa.Column("source", sa.String(length=64), nullable=False, server_default="CRAWL"),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default="CONFIRMED"),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("project_id", "method", "normalized_url", name="uq_web_endpoints_project_method_url"),
        )
        op.create_index("ix_web_endpoints_project_id", "web_endpoints", ["project_id"], unique=False)
        op.create_index("ix_web_endpoints_origin_id", "web_endpoints", ["origin_id"], unique=False)
        op.create_index("ix_web_endpoints_method", "web_endpoints", ["method"], unique=False)
        op.create_index("ix_web_endpoints_normalized_url", "web_endpoints", ["normalized_url"], unique=False)

    # 3. web_parameters
    if "web_parameters" not in tables:
        op.create_table(
            "web_parameters",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "endpoint_id",
                sa.String(length=36),
                sa.ForeignKey("web_endpoints.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("param_type", sa.String(length=32), nullable=False),
            sa.Column("value_present", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("sample_value_hash", sa.String(length=64), nullable=True),
            sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("endpoint_id", "name", "param_type", name="uq_web_parameters_endpoint_name_type"),
        )
        op.create_index("ix_web_parameters_endpoint_id", "web_parameters", ["endpoint_id"], unique=False)
        op.create_index("ix_web_parameters_name", "web_parameters", ["name"], unique=False)
        op.create_index("ix_web_parameters_param_type", "web_parameters", ["param_type"], unique=False)

    # 4. web_forms
    if "web_forms" not in tables:
        op.create_table(
            "web_forms",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "endpoint_id",
                sa.String(length=36),
                sa.ForeignKey("web_endpoints.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("action", sa.String(length=2048), nullable=False),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="POST"),
            sa.Column("enctype", sa.String(length=128), nullable=False, server_default="application/x-www-form-urlencoded"),
            sa.Column("inputs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_web_forms_endpoint_id", "web_forms", ["endpoint_id"], unique=False)

    # 5. web_javascript
    if "web_javascript" not in tables:
        op.create_table(
            "web_javascript",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "origin_id",
                sa.String(length=36),
                sa.ForeignKey("web_origins.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("url", sa.String(length=2048), nullable=False),
            sa.Column("hash", sa.String(length=64), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("source_map_url", sa.String(length=2048), nullable=True),
            sa.Column("endpoints_discovered_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("params_discovered_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("origin_id", "url", name="uq_web_javascript_origin_url"),
        )
        op.create_index("ix_web_javascript_origin_id", "web_javascript", ["origin_id"], unique=False)
        op.create_index("ix_web_javascript_url", "web_javascript", ["url"], unique=False)

    # 6. crawl_sessions
    if "crawl_sessions" not in tables:
        op.create_table(
            "crawl_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "origin_id",
                sa.String(length=36),
                sa.ForeignKey("web_origins.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("profile", sa.String(length=32), nullable=False, server_default="STANDARD"),
            sa.Column("max_depth", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("max_pages", sa.Integer(), nullable=False, server_default="100"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED"),
            sa.Column("pages_crawled", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("urls_discovered", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("urls_blocked", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_crawl_sessions_project_id", "crawl_sessions", ["project_id"], unique=False)
        op.create_index("ix_crawl_sessions_origin_id", "crawl_sessions", ["origin_id"], unique=False)
        op.create_index("ix_crawl_sessions_status", "crawl_sessions", ["status"], unique=False)

    # 7. crawl_tasks
    if "crawl_tasks" not in tables:
        op.create_table(
            "crawl_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "crawl_session_id",
                sa.String(length=36),
                sa.ForeignKey("crawl_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("url", sa.String(length=2048), nullable=False),
            sa.Column("depth", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED"),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_crawl_tasks_crawl_session_id", "crawl_tasks", ["crawl_session_id"], unique=False)
        op.create_index("ix_crawl_tasks_status", "crawl_tasks", ["status"], unique=False)

    # 8. http_observations
    if "http_observations" not in tables:
        op.create_table(
            "http_observations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "crawl_session_id",
                sa.String(length=36),
                sa.ForeignKey("crawl_sessions.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column(
                "endpoint_id",
                sa.String(length=36),
                sa.ForeignKey("web_endpoints.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("request_method", sa.String(length=16), nullable=False, server_default="GET"),
            sa.Column("url", sa.String(length=2048), nullable=False),
            sa.Column("status_code", sa.Integer(), nullable=False),
            sa.Column("content_type", sa.String(length=128), nullable=True),
            sa.Column("response_length", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("response_time_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("headers_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("body_sample", sa.Text(), nullable=True),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_http_observations_crawl_session_id", "http_observations", ["crawl_session_id"], unique=False)
        op.create_index("ix_http_observations_endpoint_id", "http_observations", ["endpoint_id"], unique=False)


def downgrade() -> None:
    op.drop_table("http_observations")
    op.drop_table("crawl_tasks")
    op.drop_table("crawl_sessions")
    op.drop_table("web_javascript")
    op.drop_table("web_forms")
    op.drop_table("web_parameters")
    op.drop_table("web_endpoints")
    op.drop_table("web_origins")

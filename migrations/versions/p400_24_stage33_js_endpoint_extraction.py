"""Stage 33 JS Endpoint Extraction tables

Revision ID: p400_24
Revises: p400_23
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_24"
down_revision: Union[str, Sequence[str], None] = "p400_23"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "js_extraction_sessions" not in existing:
        op.create_table(
            "js_extraction_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default='completed'),
            sa.Column("total_endpoints", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("resolved_endpoints", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("partially_resolved_endpoints", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("unresolved_endpoints", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_parameters", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_graphql_refs", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_websocket_refs", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("total_host_refs", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint('session_id'),
        )
        op.create_index("ix_js_ep_sess_target", "js_extraction_sessions", ['target'], unique=False)
        op.create_index("ix_js_ep_sess_created_at", "js_extraction_sessions", ['created_at'], unique=False)
    if "js_extracted_endpoints" not in existing:
        op.create_table(
            "js_extracted_endpoints",
            sa.Column("endpoint_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("raw_reference", sa.Text(), nullable=False),
            sa.Column("normalized_endpoint", sa.Text(), nullable=False),
            sa.Column("base_path", sa.String(length=256), nullable=True),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("resolution_status", sa.String(length=32), nullable=False),
            sa.Column("ast_node_type", sa.String(length=64), nullable=True),
            sa.Column("extraction_method", sa.String(length=64), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='0.85'),
            sa.Column("confidence_level", sa.String(length=32), nullable=True),
            sa.Column("confidence_reason", sa.Text(), nullable=True),
            sa.Column("http_method", sa.String(length=16), nullable=True),
            sa.Column("http_client", sa.String(length=64), nullable=True),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.Column("source_column", sa.Integer(), nullable=True),
            sa.Column("referring_page", sa.Text(), nullable=True),
            sa.Column("query_parameters_json", sa.Text(), nullable=True),
            sa.Column("path_parameters_json", sa.Text(), nullable=True),
            sa.Column("api_version", sa.String(length=32), nullable=True),
            sa.Column("host", sa.String(length=256), nullable=True),
            sa.Column("hosting_boundary", sa.String(length=64), nullable=True),
            sa.Column("is_external", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("headers_referenced_json", sa.Text(), nullable=True),
            sa.Column("content_type_referenced", sa.String(length=128), nullable=True),
            sa.Column("timeout_ms", sa.Integer(), nullable=True),
            sa.Column("provenance", sa.String(length=64), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("is_historical", sa.Boolean(), nullable=False, server_default='0'),
            sa.PrimaryKeyConstraint('endpoint_id'),
        )
        op.create_index("ix_js_ep_session_id", "js_extracted_endpoints", ['session_id'], unique=False)
        op.create_index("ix_js_ep_normalized", "js_extracted_endpoints", ['normalized_endpoint'], unique=False)
        op.create_index("ix_js_ep_category", "js_extracted_endpoints", ['category'], unique=False)
    if "js_endpoint_parameters" not in existing:
        op.create_table(
            "js_endpoint_parameters",
            sa.Column("param_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_id", sa.String(length=64), nullable=False),
            sa.Column("param_name", sa.String(length=256), nullable=False),
            sa.Column("param_type", sa.String(length=32), nullable=False),
            sa.Column("example_literal", sa.Text(), nullable=True),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.PrimaryKeyConstraint('param_id'),
        )
        op.create_index("ix_js_param_endpoint_id", "js_endpoint_parameters", ['endpoint_id'], unique=False)
        op.create_index("ix_js_param_name", "js_endpoint_parameters", ['param_name'], unique=False)
    if "js_graphql_references" not in existing:
        op.create_table(
            "js_graphql_references",
            sa.Column("graphql_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_url", sa.Text(), nullable=True),
            sa.Column("operation_type", sa.String(length=32), nullable=True),
            sa.Column("operation_name", sa.String(length=256), nullable=True),
            sa.Column("raw_document_snippet", sa.Text(), nullable=True),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='0.90'),
            sa.PrimaryKeyConstraint('graphql_id'),
        )
        op.create_index("ix_js_gql_session_id", "js_graphql_references", ['session_id'], unique=False)
    if "js_websocket_references" not in existing:
        op.create_table(
            "js_websocket_references",
            sa.Column("ws_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("url", sa.Text(), nullable=False),
            sa.Column("protocol", sa.String(length=32), nullable=False),
            sa.Column("constructor_type", sa.String(length=64), nullable=True),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("source_line", sa.Integer(), nullable=True),
            sa.Column("is_secure", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='0.95'),
            sa.PrimaryKeyConstraint('ws_id'),
        )
        op.create_index("ix_js_ws_session_id", "js_websocket_references", ['session_id'], unique=False)
    if "js_host_references" not in existing:
        op.create_table(
            "js_host_references",
            sa.Column("host_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("hostname", sa.String(length=256), nullable=False),
            sa.Column("port", sa.Integer(), nullable=True),
            sa.Column("scheme", sa.String(length=16), nullable=True),
            sa.Column("hosting_classification", sa.String(length=64), nullable=True),
            sa.Column("service_name", sa.String(length=128), nullable=True),
            sa.Column("source_script_url", sa.Text(), nullable=False),
            sa.Column("reference_count", sa.Integer(), nullable=False, server_default='1'),
            sa.PrimaryKeyConstraint('host_id'),
        )
        op.create_index("ix_js_host_session_id", "js_host_references", ['session_id'], unique=False)
        op.create_index("ix_js_host_hostname", "js_host_references", ['hostname'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "js_host_references" in existing:
        op.drop_table("js_host_references")
    if "js_websocket_references" in existing:
        op.drop_table("js_websocket_references")
    if "js_graphql_references" in existing:
        op.drop_table("js_graphql_references")
    if "js_endpoint_parameters" in existing:
        op.drop_table("js_endpoint_parameters")
    if "js_extracted_endpoints" in existing:
        op.drop_table("js_extracted_endpoints")
    if "js_extraction_sessions" in existing:
        op.drop_table("js_extraction_sessions")

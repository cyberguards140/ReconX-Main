"""Stage 34 API Endpoint Intelligence tables

Revision ID: p400_25
Revises: p400_24
Create Date: 2026-11-22 14:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "p400_25"
down_revision: Union[str, Sequence[str], None] = "p400_24"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    # 1. api_intelligence_sessions
    if "api_intelligence_sessions" not in existing_tables:
        op.create_table(
            "api_intelligence_sessions",
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("target", sa.String(length=512), nullable=False),
            sa.Column("profile", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"),
            sa.Column("total_endpoints", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("unique_paths", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_groups", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_parameters", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("resolved_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("parameterized_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("partially_resolved_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("validated_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("auth_required_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint("session_id"),
        )
        op.create_index("ix_api_sess_target", "api_intelligence_sessions", ["target"])
        op.create_index("ix_api_sess_created_at", "api_intelligence_sessions", ["created_at"])

    # 2. api_endpoints
    if "api_endpoints" not in existing_tables:
        op.create_table(
            "api_endpoints",
            sa.Column("endpoint_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("raw_reference", sa.Text(), nullable=False),
            sa.Column("canonical_url", sa.Text(), nullable=False),
            sa.Column("canonical_path", sa.Text(), nullable=False),
            sa.Column("base_url", sa.String(length=512), nullable=True),
            sa.Column("http_method", sa.String(length=16), nullable=False, server_default="GET"),
            sa.Column("methods_declared_json", sa.Text(), nullable=True),
            sa.Column("methods_observed_json", sa.Text(), nullable=True),
            sa.Column("methods_inferred_json", sa.Text(), nullable=True),
            sa.Column("category", sa.String(length=64), nullable=False),
            sa.Column("style", sa.String(length=64), nullable=False),
            sa.Column("api_version", sa.String(length=32), nullable=True),
            sa.Column("resource_noun", sa.String(length=128), nullable=True),
            sa.Column("resolution_status", sa.String(length=32), nullable=False),
            sa.Column("scope_boundary", sa.String(length=32), nullable=False),
            sa.Column("is_external", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("host", sa.String(length=256), nullable=True),
            sa.Column("auth_required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("provenance", sa.String(length=64), nullable=True),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.90"),
            sa.Column("confidence_reason", sa.Text(), nullable=True),
            sa.Column("validation_status", sa.String(length=32), nullable=False, server_default="unvalidated"),
            sa.Column("http_status_code", sa.Integer(), nullable=True),
            sa.Column("response_time_ms", sa.Float(), nullable=True),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("endpoint_id"),
        )
        op.create_index("ix_api_ep_session_id", "api_endpoints", ["session_id"])
        op.create_index("ix_api_ep_canonical_path", "api_endpoints", ["canonical_path"])
        op.create_index("ix_api_ep_category", "api_endpoints", ["category"])
        op.create_index("ix_api_ep_method", "api_endpoints", ["http_method"])

    # 3. api_endpoint_groups
    if "api_endpoint_groups" not in existing_tables:
        op.create_table(
            "api_endpoint_groups",
            sa.Column("group_id", sa.String(length=64), nullable=False),
            sa.Column("session_id", sa.String(length=64), nullable=False),
            sa.Column("base_url", sa.String(length=512), nullable=True),
            sa.Column("version_prefix", sa.String(length=32), nullable=True),
            sa.Column("resource_noun", sa.String(length=128), nullable=False),
            sa.Column("style", sa.String(length=64), nullable=False),
            sa.Column("total_endpoints", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("methods_present_json", sa.Text(), nullable=True),
            sa.Column("parameters_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("auth_percentage", sa.Float(), nullable=False, server_default="0.0"),
            sa.PrimaryKeyConstraint("group_id"),
        )
        op.create_index("ix_api_grp_session_id", "api_endpoint_groups", ["session_id"])
        op.create_index("ix_api_grp_noun", "api_endpoint_groups", ["resource_noun"])

    # 4. api_endpoint_parameters
    if "api_endpoint_parameters" not in existing_tables:
        op.create_table(
            "api_endpoint_parameters",
            sa.Column("param_id", sa.String(length=64), nullable=False),
            sa.Column("endpoint_id", sa.String(length=64), nullable=False),
            sa.Column("param_name", sa.String(length=256), nullable=False),
            sa.Column("param_location", sa.String(length=32), nullable=False),
            sa.Column("data_type", sa.String(length=32), nullable=False, server_default="string"),
            sa.Column("required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("example_value", sa.Text(), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.PrimaryKeyConstraint("param_id"),
        )
        op.create_index("ix_api_param_endpoint_id", "api_endpoint_parameters", ["endpoint_id"])
        op.create_index("ix_api_param_name", "api_endpoint_parameters", ["param_name"])

    # 5. api_endpoint_diffs
    if "api_endpoint_diffs" not in existing_tables:
        op.create_table(
            "api_endpoint_diffs",
            sa.Column("diff_id", sa.String(length=64), nullable=False),
            sa.Column("session_id_1", sa.String(length=64), nullable=False),
            sa.Column("session_id_2", sa.String(length=64), nullable=False),
            sa.Column("new_endpoints_json", sa.Text(), nullable=True),
            sa.Column("removed_endpoints_json", sa.Text(), nullable=True),
            sa.Column("modified_methods_json", sa.Text(), nullable=True),
            sa.Column("new_parameters_json", sa.Text(), nullable=True),
            sa.Column("version_changes_json", sa.Text(), nullable=True),
            sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("diff_id"),
        )
        op.create_index("ix_api_diff_sess1", "api_endpoint_diffs", ["session_id_1"])
        op.create_index("ix_api_diff_sess2", "api_endpoint_diffs", ["session_id_2"])


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing_tables = set(inspector.get_table_names())

    for tbl in [
        "api_endpoint_diffs",
        "api_endpoint_parameters",
        "api_endpoint_groups",
        "api_endpoints",
        "api_intelligence_sessions",
    ]:
        if tbl in existing_tables:
            op.drop_table(tbl)

"""phase_27_secure_ecosystem

Revision ID: g4a5b6c7d8e9
Revises: f3a4b5c6d7e8
Create Date: 2026-09-11 14:35:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "g4a5b6c7d8e9"
down_revision: str | None = "f3a4b5c6d7e8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_plugins
    if "security_plugins" not in existing_tables:
        op.create_table(
            "security_plugins",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("name", sa.String(length=128), nullable=False, unique=True, index=True),
            sa.Column("display_name", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("version", sa.String(length=32), nullable=False, server_default="1.0.0"),
            sa.Column("author", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("plugin_type", sa.String(length=64), nullable=False, server_default="CUSTOM", index=True),
            sa.Column("manifest_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("permissions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="DISCOVERED", index=True),
            sa.Column("trust_level", sa.String(length=32), nullable=False, server_default="UNTRUSTED", index=True),
            sa.Column("installation_source", sa.String(length=255), nullable=False, server_default="LOCAL"),
            sa.Column("package_hash", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("signature", sa.Text(), nullable=False, server_default=""),
            sa.Column("signing_identity", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("signature_algorithm", sa.String(length=64), nullable=False, server_default="sha256_rsa"),
            sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="UNVERIFIED"),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 2. security_plugin_executions
    if "security_plugin_executions" not in existing_tables:
        op.create_table(
            "security_plugin_executions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plugin_id", sa.String(length=36), sa.ForeignKey("security_plugins.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("version", sa.String(length=32), nullable=False, server_default="1.0.0"),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("trigger", sa.String(length=64), nullable=False, server_default="MANUAL", index=True),
            sa.Column("input_reference", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED", index=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("output_reference", sa.Text(), nullable=False, server_default=""),
            sa.Column("error_reference", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 3. security_plugin_quarantines
    if "security_plugin_quarantines" not in existing_tables:
        op.create_table(
            "security_plugin_quarantines",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("plugin_id", sa.String(length=36), sa.ForeignKey("security_plugins.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.String(length=255), nullable=False),
            sa.Column("violation_details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("quarantined_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("reviewed_by", sa.String(length=128), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 4. security_integrations
    if "security_integrations" not in existing_tables:
        op.create_table(
            "security_integrations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("integration_type", sa.String(length=64), nullable=False, server_default="CUSTOM", index=True),
            sa.Column("name", sa.String(length=128), nullable=False, index=True),
            sa.Column("provider", sa.String(length=64), nullable=False, server_default="GENERIC", index=True),
            sa.Column("configuration_reference", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CONFIGURING", index=True),
            sa.Column("health_status", sa.String(length=32), nullable=False, server_default="HEALTHY", index=True),
            sa.Column("permissions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("mappings_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("rate_limit_config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("last_health_check_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_successful_connection_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 5. security_integration_events
    if "security_integration_events" not in existing_tables:
        op.create_table(
            "security_integration_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("integration_id", sa.String(length=36), sa.ForeignKey("security_integrations.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("event_type", sa.String(length=128), nullable=False, index=True),
            sa.Column("source", sa.String(length=128), nullable=False, server_default="horizon"),
            sa.Column("direction", sa.String(length=32), nullable=False, server_default="OUTBOUND", index=True),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="QUEUED", index=True),
            sa.Column("idempotency_key", sa.String(length=128), nullable=False, index=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 6. security_webhooks
    if "security_webhooks" not in existing_tables:
        op.create_table(
            "security_webhooks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True),
            sa.Column("direction", sa.String(length=32), nullable=False, server_default="OUTBOUND", index=True),
            sa.Column("name", sa.String(length=128), nullable=False, index=True),
            sa.Column("target_url", sa.String(length=512), nullable=False),
            sa.Column("secret_hash", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("events_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1", index=True),
            sa.Column("rate_limit_per_minute", sa.Integer(), nullable=False, server_default="60"),
            sa.Column("last_triggered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("failure_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    # 7. security_webhook_deliveries
    if "security_webhook_deliveries" not in existing_tables:
        op.create_table(
            "security_webhook_deliveries",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("webhook_id", sa.String(length=36), sa.ForeignKey("security_webhooks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("event_id", sa.String(length=128), nullable=False, index=True),
            sa.Column("event_type", sa.String(length=128), nullable=False, index=True),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING", index=True),
            sa.Column("response_status_code", sa.Integer(), nullable=True),
            sa.Column("response_body", sa.Text(), nullable=True),
            sa.Column("execution_duration_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error_message", sa.Text(), nullable=False, server_default=""),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    op.drop_table("security_webhook_deliveries")
    op.drop_table("security_webhooks")
    op.drop_table("security_integration_events")
    op.drop_table("security_integrations")
    op.drop_table("security_plugin_quarantines")
    op.drop_table("security_plugin_executions")
    op.drop_table("security_plugins")

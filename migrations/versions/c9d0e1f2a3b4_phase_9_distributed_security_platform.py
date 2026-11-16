"""phase_9_distributed_security_platform_integrations_and_production_scale

Revision ID: c9d0e1f2a3b4
Revises: b8c9d0e1f2a3
Create Date: 2026-09-06 20:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c9d0e1f2a3b4"
down_revision: Union[str, Sequence[str], None] = "b8c9d0e1f2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. workers
    if "workers" not in tables:
        op.create_table(
            "workers",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("hostname", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("process_id", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("version", sa.String(length=50), nullable=False, server_default="0.1.0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="STARTING"),
            sa.Column("capabilities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("current_task_id", sa.String(length=36), nullable=True),
            sa.Column("last_heartbeat", sa.DateTime(timezone=True), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resource_usage_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("auth_token_hash", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_workers_status", "workers", ["status"])
        op.create_index("ix_workers_current_task_id", "workers", ["current_task_id"])
        op.create_index("ix_workers_last_heartbeat", "workers", ["last_heartbeat"])

    # 2. worker_leases
    if "worker_leases" not in tables:
        op.create_table(
            "worker_leases",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("task_id", sa.String(length=36), nullable=False),
            sa.Column("worker_id", sa.String(length=36), nullable=False),
            sa.Column("lease_id", sa.String(length=64), nullable=False),
            sa.Column("lease_started", sa.DateTime(timezone=True), nullable=False),
            sa.Column("lease_expiry", sa.DateTime(timezone=True), nullable=False),
            sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_worker_leases_task_id", "worker_leases", ["task_id"])
        op.create_index("ix_worker_leases_worker_id", "worker_leases", ["worker_id"])
        op.create_index("ix_worker_leases_lease_id", "worker_leases", ["lease_id"], unique=True)
        op.create_index("ix_worker_leases_lease_expiry", "worker_leases", ["lease_expiry"])
        op.create_index("ix_worker_leases_status", "worker_leases", ["status"])

    # 3. dead_letter_tasks
    if "dead_letter_tasks" in tables:
        dlq_cols = [c["name"] for c in inspector.get_columns("dead_letter_tasks")]
        if "error_type" not in dlq_cols:
            op.add_column("dead_letter_tasks", sa.Column("error_type", sa.String(length=50), nullable=False, server_default="PERMANENT"))
            op.create_index("ix_dead_letter_tasks_error_type", "dead_letter_tasks", ["error_type"])
        if "last_error" not in dlq_cols:
            op.add_column("dead_letter_tasks", sa.Column("last_error", sa.Text(), nullable=False, server_default=""))
        if "worker_id" not in dlq_cols:
            op.add_column("dead_letter_tasks", sa.Column("worker_id", sa.String(length=36), nullable=True))
        if "retry_history_json" not in dlq_cols:
            op.add_column("dead_letter_tasks", sa.Column("retry_history_json", sa.Text(), nullable=False, server_default="[]"))
    else:
        op.create_table(
            "dead_letter_tasks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("task_id", sa.String(length=36), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("task_type", sa.String(length=32), nullable=False, server_default="GENERAL"),
            sa.Column("failure_reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("last_error", sa.Text(), nullable=False, server_default=""),
            sa.Column("error_type", sa.String(length=50), nullable=False, server_default="PERMANENT"),
            sa.Column("worker_id", sa.String(length=36), nullable=True),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("retry_history_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_dead_letter_tasks_task_id", "dead_letter_tasks", ["task_id"])
        op.create_index("ix_dead_letter_tasks_project_id", "dead_letter_tasks", ["project_id"])
        op.create_index("ix_dead_letter_tasks_error_type", "dead_letter_tasks", ["error_type"])

    # 4. distributed_events
    if "distributed_events" not in tables:
        op.create_table(
            "distributed_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("event_id", sa.String(length=64), nullable=False),
            sa.Column("event_type", sa.String(length=100), nullable=False),
            sa.Column("aggregate_id", sa.String(length=64), nullable=False),
            sa.Column("aggregate_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("sequence_number", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("project_id", sa.String(length=36), nullable=True),
            sa.Column("producer", sa.String(length=100), nullable=False, server_default="horizon"),
            sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_distributed_events_event_id", "distributed_events", ["event_id"], unique=True)
        op.create_index("ix_distributed_events_event_type", "distributed_events", ["event_type"])
        op.create_index("ix_distributed_events_aggregate_id", "distributed_events", ["aggregate_id"])
        op.create_index("ix_distributed_events_sequence_number", "distributed_events", ["sequence_number"])
        op.create_index("ix_distributed_events_project_id", "distributed_events", ["project_id"])
        op.create_index("ix_distributed_events_timestamp", "distributed_events", ["timestamp"])

    # 5. distributed_locks
    if "distributed_locks" not in tables:
        op.create_table(
            "distributed_locks",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("lock_key", sa.String(length=255), nullable=False),
            sa.Column("owner_id", sa.String(length=100), nullable=False),
            sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_distributed_locks_lock_key", "distributed_locks", ["lock_key"], unique=True)
        op.create_index("ix_distributed_locks_expires_at", "distributed_locks", ["expires_at"])

    # 6. organizations
    if "organizations" not in tables:
        op.create_table(
            "organizations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("slug", sa.String(length=100), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("settings_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_organizations_name", "organizations", ["name"])
        op.create_index("ix_organizations_slug", "organizations", ["slug"], unique=True)
        op.create_index("ix_organizations_status", "organizations", ["status"])

    # 7. organization_members
    if "organization_members" not in tables:
        op.create_table(
            "organization_members",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "org_id",
                sa.String(length=36),
                sa.ForeignKey("organizations.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                sa.String(length=36),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("role", sa.String(length=32), nullable=False, server_default="ANALYST"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_organization_members_org_id", "organization_members", ["org_id"])
        op.create_index("ix_organization_members_user_id", "organization_members", ["user_id"])
        op.create_index("ix_organization_members_role", "organization_members", ["role"])

    # 8. credential_references
    if "credential_references" not in tables:
        op.create_table(
            "credential_references",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=True),
            sa.Column("org_id", sa.String(length=36), nullable=True),
            sa.Column("provider", sa.String(length=100), nullable=False, server_default="LOCAL"),
            sa.Column("scope", sa.String(length=100), nullable=False, server_default="DEFAULT"),
            sa.Column("key_id", sa.String(length=128), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("rotated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_credential_references_name", "credential_references", ["name"])
        op.create_index("ix_credential_references_project_id", "credential_references", ["project_id"])
        op.create_index("ix_credential_references_org_id", "credential_references", ["org_id"])
        op.create_index("ix_credential_references_key_id", "credential_references", ["key_id"], unique=True)
        op.create_index("ix_credential_references_status", "credential_references", ["status"])

    # 9. security_incidents
    if "security_incidents" not in tables:
        op.create_table(
            "security_incidents",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("incident_type", sa.String(length=100), nullable=False),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
            sa.Column("project_id", sa.String(length=36), nullable=True),
            sa.Column("org_id", sa.String(length=36), nullable=True),
            sa.Column("actor_id", sa.String(length=36), nullable=True),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_incidents_incident_type", "security_incidents", ["incident_type"])
        op.create_index("ix_security_incidents_severity", "security_incidents", ["severity"])
        op.create_index("ix_security_incidents_status", "security_incidents", ["status"])
        op.create_index("ix_security_incidents_project_id", "security_incidents", ["project_id"])
        op.create_index("ix_security_incidents_org_id", "security_incidents", ["org_id"])
        op.create_index("ix_security_incidents_detected_at", "security_incidents", ["detected_at"])

    # 10. integrations
    if "integrations" not in tables:
        op.create_table(
            "integrations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("provider_type", sa.String(length=50), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=True),
            sa.Column("org_id", sa.String(length=36), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("health_status", sa.String(length=32), nullable=False, server_default="HEALTHY"),
            sa.Column("last_health_check", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_integrations_name", "integrations", ["name"])
        op.create_index("ix_integrations_provider_type", "integrations", ["provider_type"])
        op.create_index("ix_integrations_project_id", "integrations", ["project_id"])
        op.create_index("ix_integrations_org_id", "integrations", ["org_id"])
        op.create_index("ix_integrations_status", "integrations", ["status"])
        op.create_index("ix_integrations_health_status", "integrations", ["health_status"])

    # 11. webhook_deliveries
    if "webhook_deliveries" not in tables:
        op.create_table(
            "webhook_deliveries",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "integration_id",
                sa.String(length=36),
                sa.ForeignKey("integrations.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("event_id", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("response_code", sa.Integer(), nullable=True),
            sa.Column("response_body", sa.Text(), nullable=False, server_default=""),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_webhook_deliveries_integration_id", "webhook_deliveries", ["integration_id"])
        op.create_index("ix_webhook_deliveries_event_id", "webhook_deliveries", ["event_id"])
        op.create_index("ix_webhook_deliveries_status", "webhook_deliveries", ["status"])

    # 12. evidence_blobs
    if "evidence_blobs" not in tables:
        op.create_table(
            "evidence_blobs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "evidence_id",
                sa.String(length=36),
                sa.ForeignKey("security_evidence.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("storage_backend", sa.String(length=50), nullable=False, server_default="LOCAL"),
            sa.Column("storage_path", sa.String(length=1024), nullable=False),
            sa.Column("sha256_hash", sa.String(length=64), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("content_type", sa.String(length=100), nullable=False, server_default="application/octet-stream"),
            sa.Column("lifecycle_state", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("retention_expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_evidence_blobs_evidence_id", "evidence_blobs", ["evidence_id"])
        op.create_index("ix_evidence_blobs_sha256_hash", "evidence_blobs", ["sha256_hash"])
        op.create_index("ix_evidence_blobs_lifecycle_state", "evidence_blobs", ["lifecycle_state"])


def downgrade() -> None:
    op.drop_table("evidence_blobs")
    op.drop_table("webhook_deliveries")
    op.drop_table("integrations")
    op.drop_table("security_incidents")
    op.drop_table("credential_references")
    op.drop_table("organization_members")
    op.drop_table("organizations")
    op.drop_table("distributed_locks")
    op.drop_table("distributed_events")
    op.drop_table("worker_leases")
    op.drop_table("workers")

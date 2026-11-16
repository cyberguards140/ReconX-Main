"""phase_43_continuous_mission_assurance

Revision ID: w0e1f2a3b4c5
Revises: v9d0e1f2a3b4
Create Date: 2026-09-12 23:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "w0e1f2a3b4c5"
down_revision: str | None = "v9d0e1f2a3b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_mission_assurance_profiles
    if "security_mission_assurance_profiles" not in existing_tables:
        op.create_table(
            "security_mission_assurance_profiles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("assurance_profile_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("program_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("mission_id", sa.String(length=64), sa.ForeignKey("security_missions.mission_id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("objective", sa.String(length=64), nullable=False, server_default="AUTHORIZATION_BOUNDARY", index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("assurance_level", sa.String(length=32), nullable=False, server_default="LEVEL_1_OBSERVED", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("assurance_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("validation_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("freshness_policy_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("revalidation_policy_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("owner", sa.String(length=128), nullable=False, server_default="system"),
            sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_proof_bundles
    if "security_proof_bundles" not in existing_tables:
        op.create_table(
            "security_proof_bundles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("bundle_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("profile_id", sa.String(length=64), sa.ForeignKey("security_mission_assurance_profiles.assurance_profile_id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("claim_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("mission_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, index=True),
            sa.Column("claim", sa.Text(), nullable=False),
            sa.Column("scope", sa.String(length=255), nullable=False),
            sa.Column("authorization", sa.Text(), nullable=False, server_default=""),
            sa.Column("method", sa.String(length=64), nullable=False, server_default="VERIFICATION"),
            sa.Column("baseline_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("observations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("validation_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradictions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("conclusion", sa.String(length=32), nullable=False, server_default="VALIDATED", index=True),
            sa.Column("proof_quality", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("timestamps_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("tool_versions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("configuration_refs_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("model_ruleset_refs_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_assurance_watches
    if "security_assurance_watches" not in existing_tables:
        op.create_table(
            "security_assurance_watches",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("watch_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("profile_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("claim_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("subject", sa.String(length=255), nullable=False, index=True),
            sa.Column("claim", sa.Text(), nullable=False, server_default=""),
            sa.Column("freshness_state", sa.String(length=32), nullable=False, server_default="FRESH", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="WATCHING", index=True),
            sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("next_check_at", sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column("changes_detected_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("new_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("contradictions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("revalidation_status", sa.String(length=32), nullable=False, server_default="NONE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 4. security_revalidation_requests
    if "security_revalidation_requests" not in existing_tables:
        op.create_table(
            "security_revalidation_requests",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("request_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("profile_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("claim_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("mission_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("trigger", sa.String(length=32), nullable=False, server_default="MANUAL", index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("authorization_reference", sa.String(length=128), nullable=False, server_default="DEFAULT"),
            sa.Column("policy_reference", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("required_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("priority_reference", sa.String(length=32), nullable=False, server_default="NORMAL", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="REQUESTED", index=True),
            sa.Column("requested_by", sa.String(length=128), nullable=False, server_default="system"),
            sa.Column("approved_by", sa.String(length=128), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_assurance_dependencies
    if "security_assurance_dependencies" not in existing_tables:
        op.create_table(
            "security_assurance_dependencies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("dependency_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("claim_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("depends_on_claim_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("dependency_type", sa.String(length=64), nullable=False, server_default="PREREQUISITE", index=True),
            sa.Column("propagation_policy", sa.String(length=32), nullable=False, server_default="AT_RISK", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 6. security_assurance_gaps
    if "security_assurance_gaps" not in existing_tables:
        op.create_table(
            "security_assurance_gaps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("gap_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("profile_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("claim_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("gap_type", sa.String(length=64), nullable=False, server_default="MISSING_VALIDATION", index=True),
            sa.Column("severity", sa.String(length=32), nullable=False, server_default="MEDIUM", index=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("affected_scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("remediation_suggestion", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )

    # 7. security_assurance_freshness
    if "security_assurance_freshness" not in existing_tables:
        op.create_table(
            "security_assurance_freshness",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("freshness_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("claim_id", sa.String(length=64), nullable=False, index=True),
            sa.Column("state", sa.String(length=32), nullable=False, server_default="FRESH", index=True),
            sa.Column("last_validated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("time_since_validation_hours", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("decay_score", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("material_changes_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("factors_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    tables = set(insp.get_table_names())

    for tbl in [
        "security_assurance_freshness",
        "security_assurance_gaps",
        "security_assurance_dependencies",
        "security_revalidation_requests",
        "security_assurance_watches",
        "security_proof_bundles",
        "security_mission_assurance_profiles",
    ]:
        if tbl in tables:
            op.drop_table(tbl)

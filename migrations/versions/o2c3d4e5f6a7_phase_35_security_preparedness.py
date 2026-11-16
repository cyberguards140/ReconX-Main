"""phase_35_security_preparedness

Revision ID: o2c3d4e5f6a7
Revises: n1b2c3d4e5f6
Create Date: 2026-09-12 15:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "o2c3d4e5f6a7"
down_revision: str | None = "n1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    existing_tables = set(insp.get_table_names())

    # 1. security_preparedness_profiles
    if "security_preparedness_profiles" not in existing_tables:
        op.create_table(
            "security_preparedness_profiles",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("preparedness_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("program_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("criticality", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("preparedness_level", sa.String(length=32), nullable=False, server_default="UNKNOWN", index=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE", index=True),
            sa.Column("owner_id", sa.String(length=36), nullable=True, index=True),
            sa.Column("domain_scores_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("readiness_matrix_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("configuration_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 2. security_preparedness_assessments
    if "security_preparedness_assessments" not in existing_tables:
        op.create_table(
            "security_preparedness_assessments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("assessment_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_preparedness_profiles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("objective", sa.String(length=64), nullable=False, server_default="ANTICIPATE_EXPOSURE", index=True),
            sa.Column("scope", sa.String(length=255), nullable=False, server_default="*"),
            sa.Column("current_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("predicted_signals_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("preparedness_gaps_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("readiness_matrix_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("existing_controls_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("recommendations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("conclusion", sa.String(length=32), nullable=False, server_default="INCONCLUSIVE", index=True),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 3. security_predictive_signals
    if "security_predictive_signals" not in existing_tables:
        op.create_table(
            "security_predictive_signals",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("signal_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_preparedness_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("signal_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("subject_id", sa.String(length=255), nullable=False, index=True),
            sa.Column("prediction", sa.Text(), nullable=False, server_default=""),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
            sa.Column("confidence_label", sa.String(length=32), nullable=False, server_default="MODERATE", index=True),
            sa.Column("confidence_interval_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("time_horizon", sa.String(length=32), nullable=False, server_default="SHORT_TERM", index=True),
            sa.Column("model_type", sa.String(length=32), nullable=False, server_default="DETERMINISTIC", index=True),
            sa.Column("model_version", sa.String(length=64), nullable=False, server_default="v1.0.0"),
            sa.Column("supporting_evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("historical_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("current_state_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("change_factors_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("dependencies_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("competing_hypotheses_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("data_quality_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="GENERATED", index=True),
            sa.Column("is_early_warning", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("is_prediction", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 4. security_preparedness_gaps
    if "security_preparedness_gaps" not in existing_tables:
        op.create_table(
            "security_preparedness_gaps",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("gap_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("profile_id", sa.String(length=36), sa.ForeignKey("security_preparedness_profiles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("signal_id", sa.String(length=36), sa.ForeignKey("security_predictive_signals.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("gap_type", sa.String(length=64), nullable=False, index=True),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("recommended_action", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN", index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 5. security_prediction_outcomes
    if "security_prediction_outcomes" not in existing_tables:
        op.create_table(
            "security_prediction_outcomes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("outcome_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("signal_id", sa.String(length=36), sa.ForeignKey("security_predictive_signals.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("actual_outcome", sa.String(length=32), nullable=False, server_default="CONFIRMED", index=True),
            sa.Column("lead_time_seconds", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("observation_window_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("prevented_outcome_type", sa.String(length=32), nullable=False, server_default="UNATTRIBUTABLE", index=True),
            sa.Column("evaluated_by", sa.String(length=64), nullable=True),
            sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 6. security_early_warnings
    if "security_early_warnings" not in existing_tables:
        op.create_table(
            "security_early_warnings",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("warning_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("signal_id", sa.String(length=36), sa.ForeignKey("security_predictive_signals.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="HIGH", index=True),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("recommended_preparation", sa.Text(), nullable=False, server_default=""),
            sa.Column("acknowledged", sa.Boolean(), nullable=False, server_default="0", index=True),
            sa.Column("acknowledged_by", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )

    # 7. security_prediction_models
    if "security_prediction_models" not in existing_tables:
        op.create_table(
            "security_prediction_models",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("model_id", sa.String(length=64), unique=True, nullable=False, index=True),
            sa.Column("organization_id", sa.String(length=36), nullable=False, server_default="org-default", index=True),
            sa.Column("name", sa.String(length=255), nullable=False, index=True),
            sa.Column("version", sa.String(length=64), nullable=False, server_default="v1.0.0", index=True),
            sa.Column("model_type", sa.String(length=32), nullable=False, server_default="DETERMINISTIC", index=True),
            sa.Column("purpose", sa.String(length=255), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PRODUCTION", index=True),
            sa.Column("input_schema_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("output_schema_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("evaluation_metrics_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, index=True),
        )


def downgrade() -> None:
    op.drop_table("security_prediction_models")
    op.drop_table("security_early_warnings")
    op.drop_table("security_prediction_outcomes")
    op.drop_table("security_preparedness_gaps")
    op.drop_table("security_predictive_signals")
    op.drop_table("security_preparedness_assessments")
    op.drop_table("security_preparedness_profiles")

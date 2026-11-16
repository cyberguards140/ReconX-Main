"""phase_16_exposure_management

Revision ID: d5e6f7a8b9c0
Revises: c3d4e5f6a7b8
Create Date: 2026-09-07 18:05:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d5e6f7a8b9c0"
down_revision: str | None = "c3d4e5f6a7b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. exposures
    op.create_table(
        "exposures",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("organization_id", sa.String(length=36), nullable=False, default="default"),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("program_id", sa.String(length=36), sa.ForeignKey("programs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("asset_id", sa.String(length=36), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=True),
        sa.Column("entity_type", sa.String(length=50), nullable=False, default="ASSET"),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("exposure_type", sa.String(length=50), nullable=False),
        sa.Column("exposure_state", sa.String(length=30), nullable=False, default="DISCOVERED"),
        sa.Column("exposure_status", sa.String(length=30), nullable=False, default="OBSERVED"),
        sa.Column("canonical_identifier", sa.String(length=512), nullable=False),
        sa.Column("canonical_hash", sa.String(length=64), nullable=False),
        sa.Column("first_observed", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_observed", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_changed", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=False, default="INTERNAL_DISCOVERY"),
        sa.Column("discovery_method", sa.String(length=50), nullable=False, default="PASSIVE_INVENTORY"),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.75),
        sa.Column("internet_exposed", sa.Boolean(), nullable=False, default=False),
        sa.Column("externally_reachable", sa.Boolean(), nullable=False, default=False),
        sa.Column("authenticated", sa.Boolean(), nullable=False, default=False),
        sa.Column("authorization_boundary", sa.String(length=100), nullable=False, default="PUBLIC"),
        sa.Column("production", sa.Boolean(), nullable=False, default=True),
        sa.Column("business_criticality", sa.String(length=20), nullable=False, default="MEDIUM"),
        sa.Column("data_sensitivity", sa.String(length=20), nullable=False, default="INTERNAL"),
        sa.Column("technical_severity", sa.String(length=20), nullable=False, default="INFO"),
        sa.Column("exploitability", sa.Float(), nullable=False, default=0.0),
        sa.Column("risk_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("attack_path_relevance", sa.Float(), nullable=False, default=0.0),
        sa.Column("blast_radius", sa.String(length=30), nullable=False, default="LOCAL"),
        sa.Column("control_coverage", sa.String(length=30), nullable=False, default="UNKNOWN"),
        sa.Column("detection_coverage", sa.String(length=30), nullable=False, default="UNKNOWN"),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("knowledge_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("intelligence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("risk_breakdown_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exposures_org_id", "exposures", ["organization_id"])
    op.create_index("ix_exposures_project_id", "exposures", ["project_id"])
    op.create_index("ix_exposures_program_id", "exposures", ["program_id"])
    op.create_index("ix_exposures_asset_id", "exposures", ["asset_id"])
    op.create_index("ix_exposures_entity_type", "exposures", ["entity_type"])
    op.create_index("ix_exposures_entity_id", "exposures", ["entity_id"])
    op.create_index("ix_exposures_type", "exposures", ["exposure_type"])
    op.create_index("ix_exposures_state", "exposures", ["exposure_state"])
    op.create_index("ix_exposures_status", "exposures", ["exposure_status"])
    op.create_index("ix_exposures_canonical_id", "exposures", ["canonical_identifier"])
    op.create_index("ix_exposures_canonical_hash", "exposures", ["canonical_hash"])
    op.create_index("ix_exposures_internet_exposed", "exposures", ["internet_exposed"])
    op.create_index("ix_exposures_externally_reachable", "exposures", ["externally_reachable"])
    op.create_index("ix_exposures_risk_score", "exposures", ["risk_score"])
    op.create_index("ix_exposures_first_observed", "exposures", ["first_observed"])
    op.create_index("ix_exposures_last_observed", "exposures", ["last_observed"])

    # 2. exposure_observations
    op.create_table(
        "exposure_observations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observation_type", sa.String(length=50), nullable=False),
        sa.Column("raw_reference", sa.Text(), nullable=False, default=""),
        sa.Column("normalized_value", sa.Text(), nullable=False, default=""),
        sa.Column("confidence", sa.Float(), nullable=False, default=1.0),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("collector", sa.String(length=100), nullable=False, default="reconx_scanner"),
        sa.Column("collection_method", sa.String(length=50), nullable=False, default="AUTOMATED"),
        sa.Column("integrity_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exposure_obs_exp_id", "exposure_observations", ["exposure_id"])
    op.create_index("ix_exposure_obs_project_id", "exposure_observations", ["project_id"])
    op.create_index("ix_exposure_obs_timestamp", "exposure_observations", ["timestamp"])
    op.create_index("ix_exposure_obs_hash", "exposure_observations", ["integrity_hash"])

    # 3. exposure_correlations
    op.create_table(
        "exposure_correlations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_type", sa.String(length=50), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=False),
        sa.Column("correlation_type", sa.String(length=50), nullable=False, default="DIRECT_MAPPING"),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.9),
        sa.Column("reason", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_corr_exp_id", "exposure_correlations", ["exposure_id"])
    op.create_index("ix_exp_corr_project_id", "exposure_correlations", ["project_id"])
    op.create_index("ix_exp_corr_target_type", "exposure_correlations", ["target_type"])
    op.create_index("ix_exp_corr_target_id", "exposure_correlations", ["target_id"])

    # 4. exposure_risk_factors
    op.create_table(
        "exposure_risk_factors",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("factor_name", sa.String(length=100), nullable=False),
        sa.Column("factor_type", sa.String(length=20), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False, default=1.0),
        sa.Column("score_impact", sa.Float(), nullable=False, default=0.0),
        sa.Column("justification", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_rf_exp_id", "exposure_risk_factors", ["exposure_id"])

    # 5. exposure_combinations
    op.create_table(
        "exposure_combinations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("combination_type", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False, default="HIGH"),
        sa.Column("risk_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.85),
        sa.Column("component_exposure_ids_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("evidence_summary", sa.Text(), nullable=False, default=""),
        sa.Column("attack_path_relevance", sa.Float(), nullable=False, default=0.0),
        sa.Column("investigation_value", sa.Float(), nullable=False, default=0.0),
        sa.Column("recommended_action", sa.Text(), nullable=False, default=""),
        sa.Column("status", sa.String(length=30), nullable=False, default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_comb_project_id", "exposure_combinations", ["project_id"])
    op.create_index("ix_exp_comb_type", "exposure_combinations", ["combination_type"])
    op.create_index("ix_exp_comb_status", "exposure_combinations", ["status"])

    # 6. exposure_blast_radius
    op.create_table(
        "exposure_blast_radius",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("impact_tier", sa.String(length=30), nullable=False, default="LOCAL"),
        sa.Column("directly_affected_assets_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("dependent_services_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("related_accounts_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("reachable_resources_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("related_data_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("attack_path_nodes_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("organizational_impact_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("rationale", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_br_exp_id", "exposure_blast_radius", ["exposure_id"])
    op.create_index("ix_exp_br_project_id", "exposure_blast_radius", ["project_id"])

    # 7. exposure_baselines
    op.create_table(
        "exposure_baselines",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, default=1),
        sa.Column("scope_type", sa.String(length=30), nullable=False, default="PROJECT"),
        sa.Column("scope_id", sa.String(length=64), nullable=False, default=""),
        sa.Column("status", sa.String(length=30), nullable=False, default="ACTIVE"),
        sa.Column("expected_domains_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_services_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_ports_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_endpoints_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_technologies_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_auth_surfaces_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("expected_environments_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_base_project_id", "exposure_baselines", ["project_id"])

    # 8. exposure_baseline_rules
    op.create_table(
        "exposure_baseline_rules",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("baseline_id", sa.String(length=36), sa.ForeignKey("exposure_baselines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_type", sa.String(length=50), nullable=False),
        sa.Column("pattern", sa.String(length=255), nullable=False),
        sa.Column("is_allowed", sa.Boolean(), nullable=False, default=True),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_brules_baseline_id", "exposure_baseline_rules", ["baseline_id"])

    # 9. exposure_policies
    op.create_table(
        "exposure_policies",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("policy_type", sa.String(length=50), nullable=False, default="SECURITY_BOUNDARY"),
        sa.Column("description", sa.Text(), nullable=False, default=""),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, default=True),
        sa.Column("allowed_exposure_types_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("restricted_ports_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("restricted_services_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("restricted_environments_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("internet_exposure_rules_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("auth_requirements_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("required_controls_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("required_detection_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_pol_project_id", "exposure_policies", ["project_id"])

    # 10. exposure_policy_violations
    op.create_table(
        "exposure_policy_violations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("policy_id", sa.String(length=36), sa.ForeignKey("exposure_policies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("violation_type", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False, default="HIGH"),
        sa.Column("message", sa.Text(), nullable=False, default=""),
        sa.Column("status", sa.String(length=30), nullable=False, default="OPEN"),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_pv_policy_id", "exposure_policy_violations", ["policy_id"])
    op.create_index("ix_exp_pv_exposure_id", "exposure_policy_violations", ["exposure_id"])
    op.create_index("ix_exp_pv_project_id", "exposure_policy_violations", ["project_id"])

    # 11. exposure_snapshots
    op.create_table(
        "exposure_snapshots",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("snapshot_label", sa.String(length=255), nullable=False),
        sa.Column("total_exposures", sa.Integer(), nullable=False, default=0),
        sa.Column("internet_facing_count", sa.Integer(), nullable=False, default=0),
        sa.Column("high_risk_count", sa.Integer(), nullable=False, default=0),
        sa.Column("unexpected_count", sa.Integer(), nullable=False, default=0),
        sa.Column("policy_violation_count", sa.Integer(), nullable=False, default=0),
        sa.Column("unprotected_count", sa.Integer(), nullable=False, default=0),
        sa.Column("overall_exposure_risk", sa.Float(), nullable=False, default=0.0),
        sa.Column("summary_json", sa.Text(), nullable=False, default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_snap_project_id", "exposure_snapshots", ["project_id"])

    # 12. exposure_snapshot_items
    op.create_table(
        "exposure_snapshot_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("snapshot_id", sa.String(length=36), sa.ForeignKey("exposure_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("exposure_id", sa.String(length=36), nullable=False),
        sa.Column("canonical_identifier", sa.String(length=512), nullable=False),
        sa.Column("exposure_type", sa.String(length=50), nullable=False),
        sa.Column("exposure_state", sa.String(length=30), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("internet_exposed", sa.Boolean(), nullable=False, default=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_si_snapshot_id", "exposure_snapshot_items", ["snapshot_id"])
    op.create_index("ix_exp_si_exposure_id", "exposure_snapshot_items", ["exposure_id"])

    # 13. exposure_diffs
    op.create_table(
        "exposure_diffs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("base_snapshot_id", sa.String(length=36), sa.ForeignKey("exposure_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_snapshot_id", sa.String(length=36), sa.ForeignKey("exposure_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("diff_type", sa.String(length=30), nullable=False),
        sa.Column("exposure_id", sa.String(length=36), nullable=False),
        sa.Column("previous_risk", sa.Float(), nullable=False, default=0.0),
        sa.Column("current_risk", sa.Float(), nullable=False, default=0.0),
        sa.Column("risk_delta", sa.Float(), nullable=False, default=0.0),
        sa.Column("explanation", sa.Text(), nullable=False, default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_diff_project_id", "exposure_diffs", ["project_id"])
    op.create_index("ix_exp_diff_base_id", "exposure_diffs", ["base_snapshot_id"])
    op.create_index("ix_exp_diff_target_id", "exposure_diffs", ["target_snapshot_id"])

    # 14. exposure_regressions
    op.create_table(
        "exposure_regressions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reappeared_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("previous_state", sa.String(length=30), nullable=False, default="RESOLVED"),
        sa.Column("current_state", sa.String(length=30), nullable=False, default="REGRESSED"),
        sa.Column("risk_delta", sa.Float(), nullable=False, default=0.0),
        sa.Column("difference_summary", sa.Text(), nullable=False, default=""),
        sa.Column("evidence_refs_json", sa.Text(), nullable=False, default="[]"),
        sa.Column("confidence", sa.Float(), nullable=False, default=0.9),
        sa.Column("status", sa.String(length=30), nullable=False, default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_regr_exp_id", "exposure_regressions", ["exposure_id"])
    op.create_index("ix_exp_regr_project_id", "exposure_regressions", ["project_id"])

    # 15. exposure_remediation_opportunities
    op.create_table(
        "exposure_remediation_opportunities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("action_type", sa.String(length=50), nullable=False),
        sa.Column("remediation_priority", sa.Integer(), nullable=False, default=1),
        sa.Column("expected_risk_reduction", sa.Float(), nullable=False, default=0.0),
        sa.Column("remediation_complexity", sa.String(length=20), nullable=False, default="LOW"),
        sa.Column("business_disruption", sa.String(length=20), nullable=False, default="NONE"),
        sa.Column("regression_risk", sa.Float(), nullable=False, default=0.1),
        sa.Column("dependency_count", sa.Integer(), nullable=False, default=0),
        sa.Column("rationale", sa.Text(), nullable=False, default=""),
        sa.Column("status", sa.String(length=30), nullable=False, default="PROPOSED"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_ro_exp_id", "exposure_remediation_opportunities", ["exposure_id"])
    op.create_index("ix_exp_ro_project_id", "exposure_remediation_opportunities", ["project_id"])

    # 16. exposure_debts
    op.create_table(
        "exposure_debts",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("unresolved_exposure_count", sa.Integer(), nullable=False, default=0),
        sa.Column("average_exposure_age_days", sa.Float(), nullable=False, default=0.0),
        sa.Column("recurring_exposure_count", sa.Integer(), nullable=False, default=0),
        sa.Column("accepted_exposure_count", sa.Integer(), nullable=False, default=0),
        sa.Column("policy_violation_count", sa.Integer(), nullable=False, default=0),
        sa.Column("missing_control_count", sa.Integer(), nullable=False, default=0),
        sa.Column("missing_detection_count", sa.Integer(), nullable=False, default=0),
        sa.Column("stale_validation_count", sa.Integer(), nullable=False, default=0),
        sa.Column("overdue_remediation_count", sa.Integer(), nullable=False, default=0),
        sa.Column("total_debt_score", sa.Float(), nullable=False, default=0.0),
        sa.Column("resolution_rate", sa.Float(), nullable=False, default=0.0),
        sa.Column("regression_rate", sa.Float(), nullable=False, default=0.0),
        sa.Column("reduction_velocity", sa.Float(), nullable=False, default=0.0),
        sa.Column("snapshot_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_debts_project_id", "exposure_debts", ["project_id"])

    # 17. exposure_suppressions
    op.create_table(
        "exposure_suppressions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("exposure_id", sa.String(length=36), sa.ForeignKey("exposures.id", ondelete="CASCADE"), nullable=False),
        sa.Column("project_id", sa.String(length=36), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("suppression_type", sa.String(length=20), nullable=False, default="TEMPORARY"),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_exp_supp_exp_id", "exposure_suppressions", ["exposure_id"])
    op.create_index("ix_exp_supp_project_id", "exposure_suppressions", ["project_id"])


def downgrade() -> None:
    op.drop_table("exposure_suppressions")
    op.drop_table("exposure_debts")
    op.drop_table("exposure_remediation_opportunities")
    op.drop_table("exposure_regressions")
    op.drop_table("exposure_diffs")
    op.drop_table("exposure_snapshot_items")
    op.drop_table("exposure_snapshots")
    op.drop_table("exposure_policy_violations")
    op.drop_table("exposure_policies")
    op.drop_table("exposure_baseline_rules")
    op.drop_table("exposure_baselines")
    op.drop_table("exposure_blast_radius")
    op.drop_table("exposure_combinations")
    op.drop_table("exposure_risk_factors")
    op.drop_table("exposure_correlations")
    op.drop_table("exposure_observations")
    op.drop_table("exposures")

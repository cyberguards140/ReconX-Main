"""Reconcile genuine schema drift: relax security_campaigns.program_id to nullable
and add missing non-unique ORM-declared secondary indexes.

Leaves 21 legacy-safe orm_nullable=False/db_nullable=True columns untouched (16 updated_at
plus assets.{normalized_value,first_seen,last_seen}, security_relationships.last_observed_at,
and validation_plans.name), all of which define Python-side ORM defaults.

Revises: p400_41
Revision ID: p400_42
"""

from alembic import op
import sqlalchemy as sa

revision = "p400_42"
down_revision = "p400_41"
branch_labels = None
depends_on = None

_MISSING_INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ('analyst_cases', 'ix_analyst_cases_report_ready', ('report_ready',)),
    ('analyst_notes', 'ix_analyst_notes_target_entity_id', ('target_entity_id',)),
    ('analyst_notes', 'ix_analyst_notes_target_entity_type', ('target_entity_type',)),
    ('assessment_sessions', 'ix_assessment_sessions_profile', ('profile',)),
    ('assets', 'ix_assets_asset_type', ('asset_type',)),
    ('attack_path_edges', 'ix_attack_path_edges_step_order', ('step_order',)),
    ('attack_paths', 'ix_attack_paths_priority_rank', ('priority_rank',)),
    ('attack_paths', 'ix_attack_paths_confidence', ('confidence',)),
    ('change_events', 'ix_change_events_change_type', ('change_type',)),
    ('change_events', 'ix_change_events_entity_id', ('entity_id',)),
    ('discovery_observations', 'ix_discovery_observations_task_id', ('task_id',)),
    ('discovery_observations', 'ix_discovery_observations_asset_id', ('asset_id',)),
    ('duplicate_risk_assessments', 'ix_duplicate_risk_assessments_program_id', ('program_id',)),
    ('exposure_blast_radius', 'ix_exposure_blast_radius_impact_tier', ('impact_tier',)),
    ('exposure_combinations', 'ix_exposure_combinations_severity', ('severity',)),
    ('exposure_debts', 'ix_exposure_debts_snapshot_date', ('snapshot_date',)),
    ('exposure_diffs', 'ix_exposure_diffs_exposure_id', ('exposure_id',)),
    ('exposure_diffs', 'ix_exposure_diffs_diff_type', ('diff_type',)),
    ('exposure_policy_violations', 'ix_exposure_policy_violations_status', ('status',)),
    ('exposure_policy_violations', 'ix_exposure_policy_violations_violation_type', ('violation_type',)),
    ('exposure_regressions', 'ix_exposure_regressions_status', ('status',)),
    ('exposure_remediation_opportunities', 'ix_exposure_remediation_opportunities_status', ('status',)),
    ('exposure_suppressions', 'ix_exposure_suppressions_status', ('status',)),
    ('exposures', 'ix_exposures_production', ('production',)),
    ('finding_submission_readiness', 'ix_finding_submission_readiness_program_id', ('program_id',)),
    ('job_execution_provenance', 'ix_job_execution_provenance_exit_status', ('exit_status',)),
    ('notifications', 'ix_notifications_severity', ('severity',)),
    ('operation_blockers', 'ix_operation_blockers_created_at', ('created_at',)),
    ('operation_checkpoints', 'ix_operation_checkpoints_created_at', ('created_at',)),
    ('operation_evidence_bundles', 'ix_operation_evidence_bundles_updated_at', ('updated_at',)),
    ('operation_evidence_bundles', 'ix_operation_evidence_bundles_created_at', ('created_at',)),
    ('operation_plans', 'ix_operation_plans_created_at', ('created_at',)),
    ('program_policies', 'ix_program_policies_program_id', ('program_id',)),
    ('program_policies', 'ix_program_policies_rules_status', ('rules_status',)),
    ('program_scope_rules', 'ix_program_scope_rules_version_id', ('version_id',)),
    ('program_scope_rules', 'ix_program_scope_rules_is_active', ('is_active',)),
    ('programs', 'ix_programs_program_type', ('program_type',)),
    ('remediation_packages', 'ix_remediation_packages_created_at', ('created_at',)),
    ('remediation_packages', 'ix_remediation_packages_updated_at', ('updated_at',)),
    ('research_notes', 'ix_research_notes_finding_id', ('finding_id',)),
    ('research_notes', 'ix_research_notes_campaign_id', ('campaign_id',)),
    ('research_tasks', 'ix_research_tasks_priority', ('priority',)),
    ('research_tasks', 'ix_research_tasks_assignee', ('assignee',)),
    ('research_tasks', 'ix_research_tasks_title', ('title',)),
    ('revalidation_events', 'ix_revalidation_events_event_type', ('event_type',)),
    ('revalidation_requirements', 'ix_revalidation_requirements_required_validation_type', ('required_validation_type',)),
    ('revalidation_requirements', 'ix_revalidation_requirements_target_type', ('target_type',)),
    ('revalidation_requirements', 'ix_revalidation_requirements_required_environment', ('required_environment',)),
    ('revalidation_requirements', 'ix_revalidation_requirements_program_id', ('program_id',)),
    ('revalidation_requirements', 'ix_revalidation_requirements_project_id', ('project_id',)),
    ('review_requests', 'ix_review_requests_reviewer_id', ('reviewer_id',)),
    ('review_requests', 'ix_review_requests_submission_id', ('submission_id',)),
    ('review_requests', 'ix_review_requests_finding_id', ('finding_id',)),
    ('review_requests', 'ix_review_requests_review_type', ('review_type',)),
    ('review_requests', 'ix_review_requests_program_id', ('program_id',)),
    ('scan_audit_trail', 'ix_scan_audit_trail_target_object_id', ('target_object_id',)),
    ('scope_rules', 'ix_scope_rules_resource_type', ('resource_type',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_program_id', ('program_id',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_contradiction_state', ('contradiction_state',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_subject_type', ('subject_type',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_dependency_state', ('dependency_state',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_status', ('status',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_change_exposure', ('change_exposure',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_evidence_quality', ('evidence_quality',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_project_id', ('project_id',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_evidence_freshness', ('evidence_freshness',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_validation_strength', ('validation_strength',)),
    ('security_assurance_assessments', 'ix_security_assurance_assessments_consistency_state', ('consistency_state',)),
    ('security_assurance_history', 'ix_security_assurance_history_trigger_reference_id', ('trigger_reference_id',)),
    ('security_assurance_policy_thresholds', 'ix_security_assurance_policy_thresholds_project_id', ('project_id',)),
    ('security_assurance_policy_thresholds', 'ix_security_assurance_policy_thresholds_minimum_acceptable_level', ('minimum_acceptable_level',)),
    ('security_campaigns', 'ix_security_campaigns_organization_id', ('organization_id',)),
    ('security_campaigns', 'ix_security_campaigns_campaign_type', ('campaign_type',)),
    ('security_campaigns', 'ix_security_campaigns_name', ('name',)),
    ('security_campaigns', 'ix_security_campaigns_budget_id', ('budget_id',)),
    ('security_campaigns', 'ix_security_campaigns_objective', ('objective',)),
    ('security_candidates', 'ix_security_candidates_rule_id', ('rule_id',)),
    ('security_case_dependencies', 'ix_security_case_dependencies_dependency_type', ('dependency_type',)),
    ('security_case_evaluations', 'ix_security_case_evaluations_support_level', ('support_level',)),
    ('security_case_evaluations', 'ix_security_case_evaluations_evaluated_at', ('evaluated_at',)),
    ('security_cases', 'ix_security_cases_environment', ('environment',)),
    ('security_cases', 'ix_security_cases_program_id', ('program_id',)),
    ('security_cases', 'ix_security_cases_support_level', ('support_level',)),
    ('security_change_groups', 'ix_security_change_groups_name', ('name',)),
    ('security_change_groups', 'ix_security_change_groups_status', ('status',)),
    ('security_change_groups', 'ix_security_change_groups_group_type', ('group_type',)),
    ('security_change_impacts', 'ix_security_change_impacts_blast_radius_category', ('blast_radius_category',)),
    ('security_change_impacts', 'ix_security_change_impacts_materiality', ('materiality',)),
    ('security_change_impacts', 'ix_security_change_impacts_impact_level', ('impact_level',)),
    ('security_change_impacts', 'ix_security_change_impacts_target_type', ('target_type',)),
    ('security_change_impacts', 'ix_security_change_impacts_impact_type', ('impact_type',)),
    ('security_changes', 'ix_security_changes_source', ('source',)),
    ('security_changes', 'ix_security_changes_detected_at', ('detected_at',)),
    ('security_changes', 'ix_security_changes_effective_at', ('effective_at',)),
    ('security_changes', 'ix_security_changes_impact_level', ('impact_level',)),
    ('security_evidence_conflicts', 'ix_security_evidence_conflicts_conflict_type', ('conflict_type',)),
    ('security_evidence_packages', 'ix_security_evidence_packages_classification', ('classification',)),
    ('security_evidence_references', 'ix_security_evidence_references_authorization_status', ('authorization_status',)),
    ('security_evidence_references', 'ix_security_evidence_references_evidence_type', ('evidence_type',)),
    ('security_evidence_references', 'ix_security_evidence_references_program_id', ('program_id',)),
    ('security_evidence_references', 'ix_security_evidence_references_freshness_status', ('freshness_status',)),
    ('security_evidence_shares', 'ix_security_evidence_shares_status', ('status',)),
    ('security_evidence_shares', 'ix_security_evidence_shares_shared_with_project', ('shared_with_project',)),
    ('security_evidence_sources', 'ix_security_evidence_sources_integration_reference', ('integration_reference',)),
    ('security_evidence_sources', 'ix_security_evidence_sources_status', ('status',)),
    ('security_evidence_sources', 'ix_security_evidence_sources_source_type', ('source_type',)),
    ('security_findings', 'ix_security_findings_resolved', ('resolved',)),
    ('security_findings', 'ix_security_findings_suppressed', ('suppressed',)),
    ('security_indicators', 'ix_security_indicators_parameter_id', ('parameter_id',)),
    ('security_mission_outcomes', 'ix_security_mission_outcomes_evaluated_at', ('evaluated_at',)),
    ('security_operations', 'ix_security_operations_created_at', ('created_at',)),
    ('security_relationships', 'ix_security_relationships_source_id', ('source_id',)),
    ('security_relationships', 'ix_security_relationships_target_id', ('target_id',)),
    ('security_relationships', 'ix_security_relationships_target_type', ('target_type',)),
    ('security_relationships', 'ix_security_relationships_source_type', ('source_type',)),
    ('security_response_clusters', 'ix_security_response_clusters_updated_at', ('updated_at',)),
    ('security_response_clusters', 'ix_security_response_clusters_created_at', ('created_at',)),
    ('security_response_conflicts', 'ix_security_response_conflicts_updated_at', ('updated_at',)),
    ('security_response_conflicts', 'ix_security_response_conflicts_created_at', ('created_at',)),
    ('security_response_escalations', 'ix_security_response_escalations_created_at', ('created_at',)),
    ('security_response_escalations', 'ix_security_response_escalations_updated_at', ('updated_at',)),
    ('security_response_exposure', 'ix_security_response_exposure_created_at', ('created_at',)),
    ('security_response_exposure', 'ix_security_response_exposure_updated_at', ('updated_at',)),
    ('security_response_impacts', 'ix_security_response_impacts_updated_at', ('updated_at',)),
    ('security_response_impacts', 'ix_security_response_impacts_created_at', ('created_at',)),
    ('security_response_playbook_runs', 'ix_security_response_playbook_runs_updated_at', ('updated_at',)),
    ('security_response_playbook_runs', 'ix_security_response_playbook_runs_created_at', ('created_at',)),
    ('security_response_playbooks', 'ix_security_response_playbooks_updated_at', ('updated_at',)),
    ('security_response_playbooks', 'ix_security_response_playbooks_created_at', ('created_at',)),
    ('security_responses', 'ix_security_responses_created_at', ('created_at',)),
    ('security_responses', 'ix_security_responses_updated_at', ('updated_at',)),
    ('security_risks', 'ix_security_risks_calculated_at', ('calculated_at',)),
    ('security_snapshots', 'ix_security_snapshots_assessment_id', ('assessment_id',)),
    ('security_syntheses', 'ix_security_syntheses_environment', ('environment',)),
    ('security_syntheses', 'ix_security_syntheses_program_id', ('program_id',)),
    ('security_syntheses', 'ix_security_syntheses_support_level', ('support_level',)),
    ('security_synthesis_evaluations', 'ix_security_synthesis_evaluations_support_level', ('support_level',)),
    ('security_synthesis_evaluations', 'ix_security_synthesis_evaluations_evaluated_at', ('evaluated_at',)),
    ('security_synthesis_snapshots', 'ix_security_synthesis_snapshots_program_id', ('program_id',)),
    ('security_synthesis_snapshots', 'ix_security_synthesis_snapshots_as_of', ('as_of',)),
    ('security_synthesis_snapshots', 'ix_security_synthesis_snapshots_environment', ('environment',)),
    ('snapshot_diffs', 'ix_snapshot_diffs_previous_snapshot_id', ('previous_snapshot_id',)),
    ('snapshot_diffs', 'ix_snapshot_diffs_current_snapshot_id', ('current_snapshot_id',)),
    ('submissions', 'ix_submissions_external_reference', ('external_reference',)),
    ('submissions', 'ix_submissions_provider', ('provider',)),
    ('threat_activities', 'ix_threat_activities_title', ('title',)),
    ('validation_execution_events', 'ix_validation_execution_events_organization_id', ('organization_id',)),
    ('validation_execution_events', 'ix_validation_execution_events_event_type', ('event_type',)),
    ('validation_executions', 'ix_validation_executions_execution_status', ('execution_status',)),
    ('validation_executions', 'ix_validation_executions_evidence_status', ('evidence_status',)),
    ('validation_executions', 'ix_validation_executions_case_update_status', ('case_update_status',)),
    ('validation_executions', 'ix_validation_executions_target_id', ('target_id',)),
    ('validation_executions', 'ix_validation_executions_project_id', ('project_id',)),
    ('validation_executions', 'ix_validation_executions_validation_result', ('validation_result',)),
    ('validation_plan_steps', 'ix_validation_plan_steps_step_type', ('step_type',)),
    ('validation_plans', 'ix_validation_plans_target_type', ('target_type',)),
    ('validation_plans', 'ix_validation_plans_environment', ('environment',)),
    ('validation_plans', 'ix_validation_plans_validation_type', ('validation_type',)),
    ('validation_plans', 'ix_validation_plans_superseded_by_plan_id', ('superseded_by_plan_id',)),
    ('validation_plans', 'ix_validation_plans_version', ('version',)),
    ('verification_approvals', 'ix_verification_approvals_operator_id', ('operator_id',)),
    ('verification_plans', 'ix_verification_plans_verification_type', ('verification_type',)),
    ('verification_plans', 'ix_verification_plans_finding_id', ('finding_id',)),
    ('workflow_runs', 'ix_workflow_runs_assessment_id', ('assessment_id',)),
    ('workflow_steps', 'ix_workflow_steps_step_name', ('step_name',)),
)


def _has_index(insp: sa.Inspector, table: str, idx_name: str, cols: tuple[str, ...]) -> bool:
    for idx in insp.get_indexes(table):
        if idx.get("name") == idx_name or tuple(idx.get("column_names") or ()) == cols:
            return True
    return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # 1. Genuine nullability defect: SecurityCampaign.program_id is nullable=True in ORM
    if insp.has_table("security_campaigns"):
        cols = {c["name"]: c for c in insp.get_columns("security_campaigns")}
        pcol = cols.get("program_id")
        if pcol is not None and not pcol.get("nullable", True):
            with op.batch_alter_table("security_campaigns") as batch:
                batch.alter_column(
                    "program_id",
                    existing_type=pcol["type"],
                    nullable=True,
                )

    # 2. Additive non-unique secondary indexes matching ORM index=True declarations
    for table, idx_name, col_names in _MISSING_INDEXES:
        if not insp.has_table(table):
            continue
        table_cols = {c["name"] for c in insp.get_columns(table)}
        if not all(c in table_cols for c in col_names):
            continue
        if not _has_index(insp, table, idx_name, col_names):
            op.create_index(idx_name, table, list(col_names), unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    for table, idx_name, _col_names in reversed(_MISSING_INDEXES):
        if insp.has_table(table):
            existing_names = {i.get("name") for i in insp.get_indexes(table)}
            if idx_name in existing_names:
                op.drop_index(idx_name, table_name=table)

    if insp.has_table("security_campaigns"):
        null_cnt = bind.execute(sa.text("SELECT COUNT(*) FROM security_campaigns WHERE program_id IS NULL")).scalar() or 0
        if null_cnt == 0:
            cols = {c["name"]: c for c in insp.get_columns("security_campaigns")}
            pcol = cols.get("program_id")
            if pcol is not None and pcol.get("nullable", True):
                with op.batch_alter_table("security_campaigns") as batch:
                    batch.alter_column(
                        "program_id",
                        existing_type=pcol["type"],
                        nullable=False,
                    )

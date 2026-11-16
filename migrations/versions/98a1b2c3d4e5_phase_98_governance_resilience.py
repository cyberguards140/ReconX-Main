"""Phase 98: Governance-Aware Assurance Resilience, Exception Intelligence & Continuous Trust Monitoring (GARTM).

Revision ID: 98a1b2c3d4e5
Revises: 97a1b2c3d4e5
Create Date: 2026-09-18 22:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '98a1b2c3d4e5'
down_revision = '97a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. governance_resilience
    if 'governance_resilience' not in existing_tables:
        op.create_table(
            'governance_resilience',
            sa.Column('resilience_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('resilience_state', sa.String(32), nullable=False),
            sa.Column('resilience_score', sa.Float(), nullable=False),
            sa.Column('dimension_scores', sa.JSON(), nullable=False),
            sa.Column('active_stress_event_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('fragile_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('sensitivity_level', sa.String(32), nullable=False, server_default='LOW'),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='98.1'),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_resil_proj_env', 'governance_resilience', ['project_id', 'environment_id'])

    # 2. governance_resilience_snapshots
    if 'governance_resilience_snapshots' not in existing_tables:
        op.create_table(
            'governance_resilience_snapshots',
            sa.Column('snapshot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('resilience_state', sa.String(32), nullable=False),
            sa.Column('resilience_score', sa.Float(), nullable=False),
            sa.Column('dimension_scores', sa.JSON(), nullable=False),
            sa.Column('checksum', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_resil_snap_proj', 'governance_resilience_snapshots', ['project_id'])

    # 3. governance_resilience_factors
    if 'governance_resilience_factors' not in existing_tables:
        op.create_table(
            'governance_resilience_factors',
            sa.Column('factor_id', sa.String(64), primary_key=True),
            sa.Column('resilience_id', sa.String(64), nullable=False),
            sa.Column('dimension', sa.String(64), nullable=False),
            sa.Column('factor_name', sa.String(128), nullable=False),
            sa.Column('weight', sa.Float(), nullable=False),
            sa.Column('score', sa.Float(), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_resil_fact_resil_id', 'governance_resilience_factors', ['resilience_id'])

    # 4. governance_stress_events
    if 'governance_stress_events' not in existing_tables:
        op.create_table(
            'governance_stress_events',
            sa.Column('event_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('event_type', sa.String(64), nullable=False),
            sa.Column('source_entity_id', sa.String(128), nullable=False),
            sa.Column('source_entity_type', sa.String(64), nullable=False),
            sa.Column('affected_entity_ids', sa.JSON(), nullable=False),
            sa.Column('scope', sa.JSON(), nullable=True),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('governance_refs', sa.JSON(), nullable=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('provenance', sa.String(64), nullable=False, server_default='SYSTEM_DERIVED'),
            sa.Column('status', sa.String(32), nullable=False, server_default='OPEN'),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_stress_proj_type', 'governance_stress_events', ['project_id', 'event_type'])

    # 5. governance_recoveries
    if 'governance_recoveries' not in existing_tables:
        op.create_table(
            'governance_recoveries',
            sa.Column('recovery_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('source_event_id', sa.String(64), nullable=False),
            sa.Column('affected_assurance_ids', sa.JSON(), nullable=False),
            sa.Column('recovery_action', sa.String(256), nullable=False),
            sa.Column('recovery_state', sa.String(64), nullable=False),
            sa.Column('detection_latency_ms', sa.Float(), nullable=True),
            sa.Column('analysis_latency_ms', sa.Float(), nullable=True),
            sa.Column('validation_latency_ms', sa.Float(), nullable=True),
            sa.Column('recovery_duration_ms', sa.Float(), nullable=True),
            sa.Column('validation_id', sa.String(64), nullable=True),
            sa.Column('evidence_id', sa.String(64), nullable=True),
            sa.Column('final_state', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_recov_proj_src', 'governance_recoveries', ['project_id', 'source_event_id'])

    # 6. governance_fragility
    if 'governance_fragility' not in existing_tables:
        op.create_table(
            'governance_fragility',
            sa.Column('fragility_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('fragility_score', sa.Float(), nullable=False),
            sa.Column('contributing_factors', sa.JSON(), nullable=False),
            sa.Column('fragile_claims', sa.JSON(), nullable=False),
            sa.Column('unhedged_dependencies', sa.JSON(), nullable=False),
            sa.Column('recommendations', sa.JSON(), nullable=False),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_gov_fragility_proj', 'governance_fragility', ['project_id'])

    # 7. governance_sensitivity
    if 'governance_sensitivity' not in existing_tables:
        op.create_table(
            'governance_sensitivity',
            sa.Column('sensitivity_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('target_entity_type', sa.String(64), nullable=False),
            sa.Column('sensitivity_level', sa.String(32), nullable=False),
            sa.Column('perturbation_factors', sa.JSON(), nullable=False),
            sa.Column('cascade_multipliers', sa.JSON(), nullable=False),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_gov_sens_proj_target', 'governance_sensitivity', ['project_id', 'target_entity_id'])

    # 8. exception_history
    if 'exception_history' not in existing_tables:
        op.create_table(
            'exception_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('lifecycle_state', sa.String(32), nullable=False),
            sa.Column('actor', sa.String(128), nullable=False),
            sa.Column('actor_role', sa.String(64), nullable=True),
            sa.Column('comment', sa.Text(), nullable=True),
            sa.Column('metadata_snapshot', sa.JSON(), nullable=True),
            sa.Column('transition_time', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_exc_hist_exc_proj', 'exception_history', ['exception_id', 'project_id'])

    # 9. exception_patterns
    if 'exception_patterns' not in existing_tables:
        op.create_table(
            'exception_patterns',
            sa.Column('pattern_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('pattern_type', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('occurrence_count', sa.Integer(), nullable=False),
            sa.Column('recurrence_class', sa.String(32), nullable=False),
            sa.Column('first_observed_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('last_observed_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_exc_pat_proj_target', 'exception_patterns', ['project_id', 'target_entity_id'])

    # 10. exception_dependencies
    if 'exception_dependencies' not in existing_tables:
        op.create_table(
            'exception_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('target_entity_type', sa.String(64), nullable=False),
            sa.Column('relationship_type', sa.String(64), nullable=False),
            sa.Column('is_single_point_of_reliance', sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        op.create_index('ix_exc_dep_exc_target', 'exception_dependencies', ['exception_id', 'target_entity_id'])

    # 11. exception_impacts
    if 'exception_impacts' not in existing_tables:
        op.create_table(
            'exception_impacts',
            sa.Column('impact_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('affected_control_ids', sa.JSON(), nullable=False),
            sa.Column('affected_objective_ids', sa.JSON(), nullable=False),
            sa.Column('affected_assurance_ids', sa.JSON(), nullable=False),
            sa.Column('revalidation_required', sa.Boolean(), nullable=False, server_default=sa.false()),
        )
        op.create_index('ix_exc_imp_exc_proj', 'exception_impacts', ['exception_id', 'project_id'])

    # 12. exception_recurrence
    if 'exception_recurrence' not in existing_tables:
        op.create_table(
            'exception_recurrence',
            sa.Column('recurrence_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('recurrence_class', sa.String(32), nullable=False),
            sa.Column('renewal_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recreation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('total_active_days', sa.Float(), nullable=False, server_default='0.0'),
        )
        op.create_index('ix_exc_rec_exc_proj', 'exception_recurrence', ['exception_id', 'project_id'])

    # 13. exception_debt
    if 'exception_debt' not in existing_tables:
        op.create_table(
            'exception_debt',
            sa.Column('debt_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('total_exception_count', sa.Integer(), nullable=False),
            sa.Column('expired_exception_count', sa.Integer(), nullable=False),
            sa.Column('recurring_exception_count', sa.Integer(), nullable=False),
            sa.Column('average_exception_age_days', sa.Float(), nullable=False),
            sa.Column('unmitigated_exception_debt_score', sa.Float(), nullable=False),
            sa.Column('affected_assurance_count', sa.Integer(), nullable=False),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_exc_debt_proj_env', 'exception_debt', ['project_id', 'environment_id'])

    # 14. trust_monitoring
    if 'trust_monitoring' not in existing_tables:
        op.create_table(
            'trust_monitoring',
            sa.Column('monitor_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(128), nullable=False),
            sa.Column('target_type', sa.String(64), nullable=False),
            sa.Column('monitoring_policy_id', sa.String(64), nullable=True),
            sa.Column('current_trust_state', sa.String(32), nullable=False),
            sa.Column('freshness_state', sa.String(32), nullable=False),
            sa.Column('last_checked_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_trust_mon_proj_target', 'trust_monitoring', ['project_id', 'target_id'])

    # 15. trust_freshness
    if 'trust_freshness' not in existing_tables:
        op.create_table(
            'trust_freshness',
            sa.Column('freshness_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('relationship_id', sa.String(128), nullable=False),
            sa.Column('validated_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('fresh_until', sa.DateTime(timezone=True), nullable=False),
            sa.Column('last_observed_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('last_revalidated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('freshness_state', sa.String(32), nullable=False),
        )
        op.create_index('ix_trust_fresh_proj_rel', 'trust_freshness', ['project_id', 'relationship_id'])

    # 16. trust_drift
    if 'trust_drift' not in existing_tables:
        op.create_table(
            'trust_drift',
            sa.Column('drift_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('drift_type', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('target_entity_type', sa.String(64), nullable=False),
            sa.Column('previous_state', sa.String(64), nullable=True),
            sa.Column('current_state', sa.String(64), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_trust_drift_proj_target', 'trust_drift', ['project_id', 'target_entity_id'])

    # 17. trust_contradictions
    if 'trust_contradictions' not in existing_tables:
        op.create_table(
            'trust_contradictions',
            sa.Column('contradiction_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('boundary_id', sa.String(64), nullable=False),
            sa.Column('evidence_a_ref', sa.String(128), nullable=False),
            sa.Column('evidence_b_ref', sa.String(128), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_trust_contra_proj_bnd', 'trust_contradictions', ['project_id', 'boundary_id'])

    # 18. trust_dependencies
    if 'trust_dependencies' not in existing_tables:
        op.create_table(
            'trust_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_objective_id', sa.String(128), nullable=False),
            sa.Column('trust_boundary_id', sa.String(128), nullable=False),
            sa.Column('external_dependency_id', sa.String(128), nullable=True),
            sa.Column('support_independence', sa.String(32), nullable=False),
        )
        op.create_index('ix_trust_dep_proj_obj', 'trust_dependencies', ['project_id', 'assurance_objective_id'])

    # 19. trust_blast_radius
    if 'trust_blast_radius' not in existing_tables:
        op.create_table(
            'trust_blast_radius',
            sa.Column('blast_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('trust_boundary_id', sa.String(128), nullable=False),
            sa.Column('affected_control_ids', sa.JSON(), nullable=False),
            sa.Column('affected_objective_ids', sa.JSON(), nullable=False),
            sa.Column('affected_assurance_ids', sa.JSON(), nullable=False),
            sa.Column('revalidation_demand', sa.Integer(), nullable=False),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_trust_blast_proj_bnd', 'trust_blast_radius', ['project_id', 'trust_boundary_id'])

    # 20. governance_monitoring_policies
    if 'governance_monitoring_policies' not in existing_tables:
        op.create_table(
            'governance_monitoring_policies',
            sa.Column('policy_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('policy_name', sa.String(128), nullable=False),
            sa.Column('scope', sa.JSON(), nullable=False),
            sa.Column('frequency_seconds', sa.Integer(), nullable=False, server_default='3600'),
            sa.Column('freshness_threshold_hours', sa.Float(), nullable=False, server_default='24.0'),
            sa.Column('trigger_conditions', sa.JSON(), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_mon_pol_proj', 'governance_monitoring_policies', ['project_id'])

    # 21. governance_early_warnings
    if 'governance_early_warnings' not in existing_tables:
        op.create_table(
            'governance_early_warnings',
            sa.Column('warning_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('signal_type', sa.String(64), nullable=False),
            sa.Column('evidence', sa.JSON(), nullable=False),
            sa.Column('historical_window_days', sa.Integer(), nullable=False),
            sa.Column('threshold_value', sa.Float(), nullable=False),
            sa.Column('current_value', sa.Float(), nullable=False),
            sa.Column('baseline_value', sa.Float(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('recommended_action', sa.String(256), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_gov_early_warn_proj', 'governance_early_warnings', ['project_id', 'signal_type'])

    # 22. governance_regressions
    if 'governance_regressions' not in existing_tables:
        op.create_table(
            'governance_regressions',
            sa.Column('regression_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('regression_type', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('previous_valid_state', sa.JSON(), nullable=False),
            sa.Column('current_degraded_state', sa.JSON(), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_gov_regress_proj', 'governance_regressions', ['project_id', 'target_entity_id'])

    # 23. governance_recovery_patterns
    if 'governance_recovery_patterns' not in existing_tables:
        op.create_table(
            'governance_recovery_patterns',
            sa.Column('pattern_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('stress_event_type', sa.String(64), nullable=False),
            sa.Column('remediation_action', sa.String(256), nullable=False),
            sa.Column('average_recovery_latency_ms', sa.Float(), nullable=False),
            sa.Column('success_rate', sa.Float(), nullable=False),
            sa.Column('sample_count', sa.Integer(), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index('ix_gov_recov_pat_proj', 'governance_recovery_patterns', ['project_id', 'stress_event_type'])


def downgrade() -> None:
    tables = [
        'governance_recovery_patterns',
        'governance_regressions',
        'governance_early_warnings',
        'governance_monitoring_policies',
        'trust_blast_radius',
        'trust_dependencies',
        'trust_contradictions',
        'trust_drift',
        'trust_freshness',
        'trust_monitoring',
        'exception_debt',
        'exception_recurrence',
        'exception_impacts',
        'exception_dependencies',
        'exception_patterns',
        'exception_history',
        'governance_sensitivity',
        'governance_fragility',
        'governance_recoveries',
        'governance_stress_events',
        'governance_resilience_factors',
        'governance_resilience_snapshots',
        'governance_resilience',
    ]
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

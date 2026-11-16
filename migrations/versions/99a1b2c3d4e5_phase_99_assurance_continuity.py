"""Phase 99: Continuous Assurance Continuity, Recovery Orchestration & Trust Preservation Engine (CACR-TPE).

Revision ID: 99a1b2c3d4e5
Revises: 98a1b2c3d4e5
Create Date: 2026-09-18 23:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '99a1b2c3d4e5'
down_revision = '98a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_continuity
    if 'assurance_continuity' not in existing_tables:
        op.create_table(
            'assurance_continuity',
            sa.Column('continuity_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('source_change_id', sa.String(64), nullable=True),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('current_state', sa.String(32), nullable=False),
            sa.Column('continuity_state', sa.String(32), nullable=False),
            sa.Column('affected_dependencies', sa.JSON(), nullable=False),
            sa.Column('preserved_dependencies', sa.JSON(), nullable=False),
            sa.Column('invalidated_dependencies', sa.JSON(), nullable=False),
            sa.Column('unknown_dependencies', sa.JSON(), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=False),
            sa.Column('validation_refs', sa.JSON(), nullable=False),
            sa.Column('governance_refs', sa.JSON(), nullable=False),
            sa.Column('trust_refs', sa.JSON(), nullable=False),
            sa.Column('snapshot_id', sa.String(64), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='99.1'),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_cont_proj_env', 'assurance_continuity', ['project_id', 'environment_id'])
        op.create_index('ix_assur_cont_claim', 'assurance_continuity', ['assurance_id'])

    # 2. assurance_continuity_snapshots
    if 'assurance_continuity_snapshots' not in existing_tables:
        op.create_table(
            'assurance_continuity_snapshots',
            sa.Column('snapshot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('total_claims', sa.Integer(), nullable=False),
            sa.Column('continuous_count', sa.Integer(), nullable=False),
            sa.Column('degraded_count', sa.Integer(), nullable=False),
            sa.Column('interrupted_count', sa.Integer(), nullable=False),
            sa.Column('recovering_count', sa.Integer(), nullable=False),
            sa.Column('restored_count', sa.Integer(), nullable=False),
            sa.Column('unknown_count', sa.Integer(), nullable=False),
            sa.Column('continuity_ratio', sa.Float(), nullable=False),
            sa.Column('checksum', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_cont_snap_proj', 'assurance_continuity_snapshots', ['project_id', 'created_at'])

    # 3. assurance_continuity_factors
    if 'assurance_continuity_factors' not in existing_tables:
        op.create_table(
            'assurance_continuity_factors',
            sa.Column('factor_id', sa.String(64), primary_key=True),
            sa.Column('continuity_id', sa.String(64), nullable=False),
            sa.Column('factor_type', sa.String(64), nullable=False),
            sa.Column('impact_weight', sa.Float(), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_cont_fact_cont', 'assurance_continuity_factors', ['continuity_id'])

    # 4. assurance_continuity_events
    if 'assurance_continuity_events' not in existing_tables:
        op.create_table(
            'assurance_continuity_events',
            sa.Column('event_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('event_type', sa.String(64), nullable=False),
            sa.Column('source_change_id', sa.String(64), nullable=True),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('payload', sa.JSON(), nullable=True),
            sa.Column('idempotency_key', sa.String(128), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_cont_evt_proj', 'assurance_continuity_events', ['project_id', 'assurance_id'])
        op.create_index('ix_assur_cont_evt_idemp', 'assurance_continuity_events', ['idempotency_key'])

    # 5. assurance_recovery_plans
    if 'assurance_recovery_plans' not in existing_tables:
        op.create_table(
            'assurance_recovery_plans',
            sa.Column('recovery_plan_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('source_change_id', sa.String(64), nullable=True),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('expected_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('authorization_state', sa.String(32), nullable=False, server_default='AUTHORIZED'),
            sa.Column('policy_state', sa.String(32), nullable=False, server_default='COMPLIANT'),
            sa.Column('trust_state', sa.String(32), nullable=False, server_default='VERIFIED'),
            sa.Column('validation_plan', sa.JSON(), nullable=True),
            sa.Column('required_evidence', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index('ix_assur_recov_plan_proj', 'assurance_recovery_plans', ['project_id', 'assurance_id'])

    # 6. assurance_recovery_objectives
    if 'assurance_recovery_objectives' not in existing_tables:
        op.create_table(
            'assurance_recovery_objectives',
            sa.Column('objective_id', sa.String(64), primary_key=True),
            sa.Column('recovery_plan_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('target_state', sa.String(32), nullable=False),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('required_conditions', sa.JSON(), nullable=False),
            sa.Column('required_evidence', sa.JSON(), nullable=False),
            sa.Column('required_validation', sa.JSON(), nullable=False),
            sa.Column('dependencies', sa.JSON(), nullable=False),
            sa.Column('policy_requirements', sa.JSON(), nullable=True),
            sa.Column('trust_requirements', sa.JSON(), nullable=True),
            sa.Column('freshness_requirements', sa.JSON(), nullable=True),
            sa.Column('authorization_requirements', sa.JSON(), nullable=True),
            sa.Column('priority', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_obj_plan', 'assurance_recovery_objectives', ['recovery_plan_id'])

    # 7. assurance_recovery_steps
    if 'assurance_recovery_steps' not in existing_tables:
        op.create_table(
            'assurance_recovery_steps',
            sa.Column('step_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('step_name', sa.String(128), nullable=False),
            sa.Column('validation_action', sa.String(64), nullable=False),
            sa.Column('target_control_id', sa.String(64), nullable=True),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('sequence_order', sa.Integer(), nullable=False),
            sa.Column('execution_duration_ms', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_step_obj', 'assurance_recovery_steps', ['objective_id'])

    # 8. assurance_recovery_dependencies
    if 'assurance_recovery_dependencies' not in existing_tables:
        op.create_table(
            'assurance_recovery_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('step_id', sa.String(64), nullable=False),
            sa.Column('prerequisite_step_id', sa.String(64), nullable=False),
            sa.Column('dependency_state', sa.String(32), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_dep_step', 'assurance_recovery_dependencies', ['step_id', 'prerequisite_step_id'])

    # 9. assurance_recovery_evidence
    if 'assurance_recovery_evidence' not in existing_tables:
        op.create_table(
            'assurance_recovery_evidence',
            sa.Column('evidence_link_id', sa.String(64), primary_key=True),
            sa.Column('step_id', sa.String(64), nullable=False),
            sa.Column('evidence_id', sa.String(64), nullable=False),
            sa.Column('evidence_type', sa.String(64), nullable=False),
            sa.Column('is_reused', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('reuse_compatibility', sa.String(32), nullable=True),
            sa.Column('provenance', sa.String(128), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_ev_step', 'assurance_recovery_evidence', ['step_id'])

    # 10. assurance_recovery_history
    if 'assurance_recovery_history' not in existing_tables:
        op.create_table(
            'assurance_recovery_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('recovery_plan_id', sa.String(64), nullable=False),
            sa.Column('from_status', sa.String(32), nullable=False),
            sa.Column('to_status', sa.String(32), nullable=False),
            sa.Column('actor', sa.String(128), nullable=False),
            sa.Column('reason', sa.Text(), nullable=True),
            sa.Column('tamper_hash', sa.String(64), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_hist_plan', 'assurance_recovery_history', ['recovery_plan_id'])

    # 11. assurance_recovery_debt
    if 'assurance_recovery_debt' not in existing_tables:
        op.create_table(
            'assurance_recovery_debt',
            sa.Column('debt_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('debt_state', sa.String(32), nullable=False),
            sa.Column('age_days', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('required_validations_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blocked_steps_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unknown_conditions_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('debt_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('last_evaluated_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_debt_proj', 'assurance_recovery_debt', ['project_id', 'assurance_id'])

    # 12. assurance_recovery_failures
    if 'assurance_recovery_failures' not in existing_tables:
        op.create_table(
            'assurance_recovery_failures',
            sa.Column('failure_id', sa.String(64), primary_key=True),
            sa.Column('recovery_plan_id', sa.String(64), nullable=False),
            sa.Column('step_id', sa.String(64), nullable=True),
            sa.Column('failure_type', sa.String(64), nullable=False),
            sa.Column('failure_message', sa.Text(), nullable=False),
            sa.Column('is_transient', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_fail_plan', 'assurance_recovery_failures', ['recovery_plan_id'])

    # 13. assurance_recovery_contradictions
    if 'assurance_recovery_contradictions' not in existing_tables:
        op.create_table(
            'assurance_recovery_contradictions',
            sa.Column('contradiction_id', sa.String(64), primary_key=True),
            sa.Column('recovery_plan_id', sa.String(64), nullable=False),
            sa.Column('primary_validation_id', sa.String(64), nullable=False),
            sa.Column('conflicting_validation_id', sa.String(64), nullable=False),
            sa.Column('primary_claim_value', sa.String(64), nullable=False),
            sa.Column('conflicting_claim_value', sa.String(64), nullable=False),
            sa.Column('contradiction_severity', sa.String(32), nullable=False, server_default='HIGH'),
            sa.Column('routed_to_phase79', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_contra_plan', 'assurance_recovery_contradictions', ['recovery_plan_id'])

    # 14. assurance_recovery_regressions
    if 'assurance_recovery_regressions' not in existing_tables:
        op.create_table(
            'assurance_recovery_regressions',
            sa.Column('regression_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('previous_recovery_plan_id', sa.String(64), nullable=False),
            sa.Column('recovery_regression_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('time_between_recovery_and_regression_sec', sa.Float(), nullable=False),
            sa.Column('recurrence_pattern', sa.String(64), nullable=False),
            sa.Column('dependency_pattern', sa.String(64), nullable=True),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_recov_regr_proj', 'assurance_recovery_regressions', ['project_id', 'assurance_id'])

    # 15. trust_continuity
    if 'trust_continuity' not in existing_tables:
        op.create_table(
            'trust_continuity',
            sa.Column('trust_continuity_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(64), nullable=False),
            sa.Column('target_type', sa.String(64), nullable=False),
            sa.Column('trust_continuity_state', sa.String(32), nullable=False),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('fresh_until', sa.DateTime(timezone=True), nullable=True),
            sa.Column('affected_assurance_ids', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_cont_proj_target', 'trust_continuity', ['project_id', 'target_id'])

    # 16. trust_continuity_history
    if 'trust_continuity_history' not in existing_tables:
        op.create_table(
            'trust_continuity_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('trust_continuity_id', sa.String(64), nullable=False),
            sa.Column('from_state', sa.String(32), nullable=False),
            sa.Column('to_state', sa.String(32), nullable=False),
            sa.Column('reason', sa.Text(), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_cont_hist_id', 'trust_continuity_history', ['trust_continuity_id'])

    # 17. trust_preservation_records
    if 'trust_preservation_records' not in existing_tables:
        op.create_table(
            'trust_preservation_records',
            sa.Column('preservation_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('change_event_id', sa.String(64), nullable=False),
            sa.Column('total_trust_dependencies', sa.Integer(), nullable=False),
            sa.Column('preserved_count', sa.Integer(), nullable=False),
            sa.Column('uncertain_count', sa.Integer(), nullable=False),
            sa.Column('invalidated_count', sa.Integer(), nullable=False),
            sa.Column('preservation_score', sa.Float(), nullable=False),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_pres_proj_change', 'trust_preservation_records', ['project_id', 'change_event_id'])


def downgrade() -> None:
    op.drop_table('trust_preservation_records')
    op.drop_table('trust_continuity_history')
    op.drop_table('trust_continuity')
    op.drop_table('assurance_recovery_regressions')
    op.drop_table('assurance_recovery_contradictions')
    op.drop_table('assurance_recovery_failures')
    op.drop_table('assurance_recovery_debt')
    op.drop_table('assurance_recovery_history')
    op.drop_table('assurance_recovery_evidence')
    op.drop_table('assurance_recovery_dependencies')
    op.drop_table('assurance_recovery_steps')
    op.drop_table('assurance_recovery_objectives')
    op.drop_table('assurance_recovery_plans')
    op.drop_table('assurance_continuity_events')
    op.drop_table('assurance_continuity_factors')
    op.drop_table('assurance_continuity_snapshots')
    op.drop_table('assurance_continuity')

"""Phase 94: Continuous Assurance Maintenance, Change Impact Intelligence & Autonomous Revalidation Control Engine.

Revision ID: 94a1b2c3d4e5
Revises: 93a1b2c3d4e5
Create Date: 2026-09-18 18:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '94a1b2c3d4e5'
down_revision = '93a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_maintenance
    if 'assurance_maintenance' not in existing_tables:
        op.create_table(
            'assurance_maintenance',
            sa.Column('maintenance_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('target_id', sa.String(64), nullable=True),
            sa.Column('asset_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('current_state', sa.String(32), nullable=False),
            sa.Column('maintenance_reason', sa.Text(), nullable=False),
            sa.Column('change_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('affected_change_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('valid_evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('stale_evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('invalid_evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('last_validation', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_change', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_assurance_update', sa.DateTime(timezone=True), nullable=True),
            sa.Column('revalidation_required', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('revalidation_reason', sa.Text(), nullable=True),
            sa.Column('expected_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('resilience_state', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('effectiveness_state', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_project_control', 'assurance_maintenance', ['project_id', 'control_id'])
        op.create_index('ix_maint_objective_state', 'assurance_maintenance', ['objective_id', 'current_state'])
        op.create_index('ix_maint_target_asset', 'assurance_maintenance', ['target_id', 'asset_id'])

    # 2. assurance_maintenance_history
    if 'assurance_maintenance_history' not in existing_tables:
        op.create_table(
            'assurance_maintenance_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('maintenance_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('transition_reason', sa.Text(), nullable=False),
            sa.Column('triggering_change_id', sa.String(64), nullable=True),
            sa.Column('triggering_validation_id', sa.String(64), nullable=True),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_hist_maint_id', 'assurance_maintenance_history', ['maintenance_id'])
        op.create_index('ix_maint_hist_proj_id', 'assurance_maintenance_history', ['project_id'])

    # 3. change_impacts
    if 'change_impacts' not in existing_tables:
        op.create_table(
            'change_impacts',
            sa.Column('impact_id', sa.String(64), primary_key=True),
            sa.Column('change_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('change_type', sa.String(32), nullable=False),
            sa.Column('impact_category', sa.String(32), nullable=False),
            sa.Column('affected_assets', sa.JSON(), nullable=False),
            sa.Column('affected_controls', sa.JSON(), nullable=False),
            sa.Column('affected_objectives', sa.JSON(), nullable=False),
            sa.Column('affected_evidence', sa.JSON(), nullable=False),
            sa.Column('affected_findings', sa.JSON(), nullable=False),
            sa.Column('affected_paths', sa.JSON(), nullable=False),
            sa.Column('affected_assurance', sa.JSON(), nullable=False),
            sa.Column('impact_confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('impact_reason', sa.Text(), nullable=False),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_change_impacts_change_id', 'change_impacts', ['change_id'])
        op.create_index('ix_change_impacts_proj_id', 'change_impacts', ['project_id'])

    # 4. assurance_maintenance_decisions
    if 'assurance_maintenance_decisions' not in existing_tables:
        op.create_table(
            'assurance_maintenance_decisions',
            sa.Column('decision_id', sa.String(64), primary_key=True),
            sa.Column('maintenance_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('decision', sa.String(32), nullable=False),
            sa.Column('decision_factors', sa.JSON(), nullable=False),
            sa.Column('revalidation_urgency', sa.String(32), nullable=False, server_default='NORMAL'),
            sa.Column('rationale', sa.Text(), nullable=False),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('decided_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_decisions_maint_id', 'assurance_maintenance_decisions', ['maintenance_id'])
        op.create_index('ix_maint_decisions_proj_id', 'assurance_maintenance_decisions', ['project_id'])

    # 5. maintenance_triggers
    if 'maintenance_triggers' not in existing_tables:
        op.create_table(
            'maintenance_triggers',
            sa.Column('trigger_id', sa.String(64), primary_key=True),
            sa.Column('trigger_fingerprint', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('trigger_type', sa.String(32), nullable=False),
            sa.Column('source_event', sa.String(64), nullable=False),
            sa.Column('affected_entity', sa.String(128), nullable=False),
            sa.Column('affected_assurance', sa.String(64), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=False),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_triggers_fingerprint', 'maintenance_triggers', ['trigger_fingerprint'])
        op.create_index('ix_maint_triggers_proj_id', 'maintenance_triggers', ['project_id'])

    # 6. maintenance_work_items
    if 'maintenance_work_items' not in existing_tables:
        op.create_table(
            'maintenance_work_items',
            sa.Column('maintenance_work_id', sa.String(64), primary_key=True),
            sa.Column('maintenance_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(64), nullable=True),
            sa.Column('asset_id', sa.String(64), nullable=True),
            sa.Column('action', sa.String(64), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('priority', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('expected_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('dependencies', sa.JSON(), nullable=False),
            sa.Column('policy_requirements', sa.JSON(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='CREATED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_work_maint_id', 'maintenance_work_items', ['maintenance_id'])
        op.create_index('ix_maint_work_proj_status', 'maintenance_work_items', ['project_id', 'status'])

    # 7. evidence_reuse_decisions
    if 'evidence_reuse_decisions' not in existing_tables:
        op.create_table(
            'evidence_reuse_decisions',
            sa.Column('reuse_decision_id', sa.String(64), primary_key=True),
            sa.Column('evidence_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('decision', sa.String(32), nullable=False),
            sa.Column('compatibility_factors', sa.JSON(), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_reuse_decisions_ev_id', 'evidence_reuse_decisions', ['evidence_id'])
        op.create_index('ix_reuse_decisions_proj_id', 'evidence_reuse_decisions', ['project_id'])

    # 8. assurance_continuity
    if 'assurance_continuity' not in existing_tables:
        op.create_table(
            'assurance_continuity',
            sa.Column('continuity_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('continuity_start', sa.DateTime(timezone=True), nullable=False),
            sa.Column('continuity_break', sa.DateTime(timezone=True), nullable=True),
            sa.Column('continuity_recovery', sa.DateTime(timezone=True), nullable=True),
            sa.Column('validation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('maintenance_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('invalidations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('revalidations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_reuse', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('assurance_downtime', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_continuity_proj_obj', 'assurance_continuity', ['project_id', 'objective_id'])

    # 9. assurance_gaps
    if 'assurance_gaps' not in existing_tables:
        op.create_table(
            'assurance_gaps',
            sa.Column('gap_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('state', sa.String(32), nullable=False),
            sa.Column('gap_start', sa.DateTime(timezone=True), nullable=False),
            sa.Column('gap_end', sa.DateTime(timezone=True), nullable=True),
            sa.Column('assurance_gap_duration', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('detection_latency', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('revalidation_latency', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('recovery_latency', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gaps_proj_obj', 'assurance_gaps', ['project_id', 'objective_id'])

    # 10. maintenance_effectiveness
    if 'maintenance_effectiveness' not in existing_tables:
        op.create_table(
            'maintenance_effectiveness',
            sa.Column('effectiveness_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('maintenance_actions', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('useful_validations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('redundant_validations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_reused', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_invalidated', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('uncertainty_reduced', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('assurance_restored', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validation_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('maintenance_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('metrics', sa.JSON(), nullable=False),
            sa.Column('sample_size', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_eff_proj', 'maintenance_effectiveness', ['project_id'])

    # 11. maintenance_drift
    if 'maintenance_drift' not in existing_tables:
        op.create_table(
            'maintenance_drift',
            sa.Column('drift_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('drift_detected', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('revalidation_demand_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('evidence_reuse_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('validation_cost_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('recovery_time_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('control_volatility_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('contradiction_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('assurance_gap_drift', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('provenance', sa.JSON(), nullable=False),
            sa.Column('sample_size', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_drift_proj', 'maintenance_drift', ['project_id'])

    # 12. maintenance_debt
    if 'maintenance_debt' not in existing_tables:
        op.create_table(
            'maintenance_debt',
            sa.Column('debt_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('debt_class', sa.String(32), nullable=False),
            sa.Column('debt_factors', sa.JSON(), nullable=False),
            sa.Column('age_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('recurrence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_debt_proj_ctrl', 'maintenance_debt', ['project_id', 'control_id'])

    # 13. maintenance_policies
    if 'maintenance_policies' not in existing_tables:
        op.create_table(
            'maintenance_policies',
            sa.Column('policy_id', sa.String(64), primary_key=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('scope_level', sa.String(32), nullable=False),
            sa.Column('scope_id', sa.String(64), nullable=True),
            sa.Column('evidence_freshness', sa.JSON(), nullable=False),
            sa.Column('change_triggers', sa.JSON(), nullable=False),
            sa.Column('control_triggers', sa.JSON(), nullable=False),
            sa.Column('revalidation_rules', sa.JSON(), nullable=False),
            sa.Column('minimum_evidence', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('reproducibility_requirement', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('criticality_rules', sa.JSON(), nullable=False),
            sa.Column('expiration_rules', sa.JSON(), nullable=False),
            sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_maint_policies_scope', 'maintenance_policies', ['scope_level', 'scope_id'])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'maintenance_policies',
        'maintenance_debt',
        'maintenance_drift',
        'maintenance_effectiveness',
        'assurance_gaps',
        'assurance_continuity',
        'evidence_reuse_decisions',
        'maintenance_work_items',
        'maintenance_triggers',
        'assurance_maintenance_decisions',
        'change_impacts',
        'assurance_maintenance_history',
        'assurance_maintenance',
    ]
    for tbl in tables:
        if tbl in existing_tables:
            op.drop_table(tbl)

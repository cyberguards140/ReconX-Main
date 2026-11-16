"""Phase 93: Assurance Resilience, Control Stability & Continuous Security Confidence Engine.

Revision ID: 93a1b2c3d4e5
Revises: 92a1b2c3d4e5
Create Date: 2026-09-17 08:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '93a1b2c3d4e5'
down_revision = '92a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_resilience
    if 'assurance_resilience' not in existing_tables:
        op.create_table(
            'assurance_resilience',
            sa.Column('resilience_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('target_id', sa.String(64), nullable=True),
            sa.Column('asset_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('state', sa.String(32), nullable=False),
            sa.Column('stability_state', sa.String(32), nullable=False),
            sa.Column('change_resilience_state', sa.String(32), nullable=False),
            sa.Column('recovery_state', sa.String(32), nullable=False),
            sa.Column('evidence_stability_state', sa.String(32), nullable=False),
            sa.Column('resilience_dimensions', sa.JSON(), nullable=False),
            sa.Column('baseline_assurance', sa.String(32), nullable=False),
            sa.Column('current_assurance', sa.String(32), nullable=False),
            sa.Column('uncertainty', sa.Float(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('change_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('degradation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recovery_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('revalidation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('mean_time_to_detect', sa.Float(), nullable=True),
            sa.Column('mean_time_to_validate', sa.Float(), nullable=True),
            sa.Column('mean_time_to_recover', sa.Float(), nullable=True),
            sa.Column('last_change', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_degradation', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_recovery', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_validation', sa.DateTime(timezone=True), nullable=True),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_resilience_project', 'assurance_resilience', ['project_id'])
        op.create_index('ix_resilience_control', 'assurance_resilience', ['control_id'])
        op.create_index('ix_resilience_objective', 'assurance_resilience', ['objective_id'])
        op.create_index('ix_resilience_state', 'assurance_resilience', ['state'])
        op.create_index('ix_resilience_proj_ctrl', 'assurance_resilience', ['project_id', 'control_id'])

    # 2. assurance_resilience_history
    if 'assurance_resilience_history' not in existing_tables:
        op.create_table(
            'assurance_resilience_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('resilience_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('transition_reason', sa.Text(), nullable=False),
            sa.Column('triggering_change_id', sa.String(64), nullable=True),
            sa.Column('triggering_validation_id', sa.String(64), nullable=True),
            sa.Column('resilience_dimensions', sa.JSON(), nullable=False),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_res_hist_resilience', 'assurance_resilience_history', ['resilience_id'])
        op.create_index('ix_res_hist_project', 'assurance_resilience_history', ['project_id'])

    # 3. assurance_dependencies
    if 'assurance_dependencies' not in existing_tables:
        op.create_table(
            'assurance_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('source_entity', sa.String(128), nullable=False),
            sa.Column('destination_entity', sa.String(128), nullable=False),
            sa.Column('relationship_type', sa.String(32), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('evidence_refs', sa.JSON(), nullable=False),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
        )
        op.create_index('ix_ass_dep_project', 'assurance_dependencies', ['project_id'])
        op.create_index('ix_ass_dep_source', 'assurance_dependencies', ['source_entity'])
        op.create_index('ix_ass_dep_dest', 'assurance_dependencies', ['destination_entity'])

    # 4. control_stability
    if 'control_stability' not in existing_tables:
        op.create_table(
            'control_stability',
            sa.Column('stability_id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_tier', sa.String(32), nullable=False, server_default='PRODUCTION'),
            sa.Column('state', sa.String(32), nullable=False),
            sa.Column('validation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('regression_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recovery_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('change_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('contradiction_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('is_fragile', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('fragility_reasons', sa.JSON(), nullable=True),
            sa.Column('reproducibility_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ctrl_stab_control', 'control_stability', ['control_id'])
        op.create_index('ix_ctrl_stab_project', 'control_stability', ['project_id'])

    # 5. resilience_degradation
    if 'resilience_degradation' not in existing_tables:
        op.create_table(
            'resilience_degradation',
            sa.Column('degradation_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('previous_assurance', sa.String(32), nullable=False),
            sa.Column('degraded_assurance', sa.String(32), nullable=False),
            sa.Column('root_cause_classification', sa.String(64), nullable=False),
            sa.Column('change_ref', sa.String(64), nullable=True),
            sa.Column('evidence_refs', sa.JSON(), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index('ix_res_deg_project', 'resilience_degradation', ['project_id'])
        op.create_index('ix_res_deg_control', 'resilience_degradation', ['control_id'])
        op.create_index('ix_res_deg_objective', 'resilience_degradation', ['objective_id'])

    # 6. resilience_recovery
    if 'resilience_recovery' not in existing_tables:
        op.create_table(
            'resilience_recovery',
            sa.Column('recovery_id', sa.String(64), primary_key=True),
            sa.Column('degradation_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('lifecycle_stage', sa.String(32), nullable=False),
            sa.Column('classification', sa.String(32), nullable=False),
            sa.Column('confidence_state', sa.String(32), nullable=False),
            sa.Column('time_to_detect_seconds', sa.Float(), nullable=True),
            sa.Column('time_to_validate_seconds', sa.Float(), nullable=True),
            sa.Column('time_to_recovery_seconds', sa.Float(), nullable=True),
            sa.Column('validation_attempts', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('revalidation_evidence_refs', sa.JSON(), nullable=False),
            sa.Column('is_confirmed', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_res_rec_degradation', 'resilience_recovery', ['degradation_id'])
        op.create_index('ix_res_rec_project', 'resilience_recovery', ['project_id'])
        op.create_index('ix_res_rec_control', 'resilience_recovery', ['control_id'])

    # 7. assurance_change_links
    if 'assurance_change_links' not in existing_tables:
        op.create_table(
            'assurance_change_links',
            sa.Column('link_id', sa.String(64), primary_key=True),
            sa.Column('change_id', sa.String(64), nullable=False),
            sa.Column('change_class', sa.String(32), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(64), nullable=True),
            sa.Column('affected_controls', sa.JSON(), nullable=False),
            sa.Column('affected_objectives', sa.JSON(), nullable=False),
            sa.Column('affected_evidence', sa.JSON(), nullable=False),
            sa.Column('requires_revalidation', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ass_chg_change', 'assurance_change_links', ['change_id'])
        op.create_index('ix_ass_chg_project', 'assurance_change_links', ['project_id'])

    # 8. evidence_resilience
    if 'evidence_resilience' not in existing_tables:
        op.create_table(
            'evidence_resilience',
            sa.Column('record_id', sa.String(64), primary_key=True),
            sa.Column('evidence_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('state', sa.String(32), nullable=False),
            sa.Column('expiration_class', sa.String(32), nullable=True),
            sa.Column('freshness_score', sa.Float(), nullable=False),
            sa.Column('reproducibility_score', sa.Float(), nullable=False),
            sa.Column('scope_compatibility', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('control_compatibility', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('is_invalidated', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('invalidated_by_change_id', sa.String(64), nullable=True),
            sa.Column('last_verified_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ev_res_evidence', 'evidence_resilience', ['evidence_id'])
        op.create_index('ix_ev_res_objective', 'evidence_resilience', ['objective_id'])

    # 9. revalidation_triggers
    if 'revalidation_triggers' not in existing_tables:
        op.create_table(
            'revalidation_triggers',
            sa.Column('trigger_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('reason', sa.String(64), nullable=False),
            sa.Column('urgency', sa.String(32), nullable=False, server_default='HIGH'),
            sa.Column('expected_information_gain', sa.Float(), nullable=False),
            sa.Column('estimated_cost', sa.Float(), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=False),
            sa.Column('is_scheduled', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('scheduled_plan_id', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_reval_trig_project', 'revalidation_triggers', ['project_id'])
        op.create_index('ix_reval_trig_objective', 'revalidation_triggers', ['objective_id'])
        op.create_index('ix_reval_trig_control', 'revalidation_triggers', ['control_id'])

    # 10. resilience_metrics
    if 'resilience_metrics' not in existing_tables:
        op.create_table(
            'resilience_metrics',
            sa.Column('metric_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('mean_time_to_detect', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_time_to_validate', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_time_to_recover', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('total_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('stable_controls_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('fragile_controls_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('degraded_controls_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('revalidation_demand_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_res_met_project', 'resilience_metrics', ['project_id'])

    # 11. resilience_forecasts
    if 'resilience_forecasts' not in existing_tables:
        op.create_table(
            'resilience_forecasts',
            sa.Column('forecast_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('forecast_type', sa.String(64), nullable=False),
            sa.Column('projection_label', sa.String(32), nullable=False, server_default='PROJECTED'),
            sa.Column('projected_value', sa.Float(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('historical_window_days', sa.Integer(), nullable=False),
            sa.Column('sample_count', sa.Integer(), nullable=False),
            sa.Column('assumptions', sa.JSON(), nullable=False),
            sa.Column('limitations', sa.JSON(), nullable=False),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v1.0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_res_fc_project', 'resilience_forecasts', ['project_id'])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'resilience_forecasts',
        'resilience_metrics',
        'revalidation_triggers',
        'evidence_resilience',
        'assurance_change_links',
        'resilience_recovery',
        'resilience_degradation',
        'control_stability',
        'assurance_dependencies',
        'assurance_resilience_history',
        'assurance_resilience',
    ]
    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

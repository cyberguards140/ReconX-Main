"""Phase 92: Security Assurance Effectiveness, Validation Outcome Intelligence & Autonomous Coverage Optimization.

Revision ID: 92a1b2c3d4e5
Revises: 91a1b2c3d4e5
Create Date: 2026-09-17 07:35:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '92a1b2c3d4e5'
down_revision = '91a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. validation_outcomes
    if 'validation_outcomes' not in existing_tables:
        op.create_table(
            'validation_outcomes',
            sa.Column('outcome_id', sa.String(64), primary_key=True),
            sa.Column('validation_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('scope', sa.JSON(), nullable=False),
            sa.Column('execution_state', sa.String(32), nullable=False),
            sa.Column('evidence_state', sa.String(32), nullable=False),
            sa.Column('uncertainty_before', sa.Float(), nullable=False),
            sa.Column('uncertainty_after', sa.Float(), nullable=False),
            sa.Column('assurance_before', sa.String(32), nullable=False),
            sa.Column('assurance_after', sa.String(32), nullable=False),
            sa.Column('evidence_delta', sa.JSON(), nullable=False),
            sa.Column('assurance_delta', sa.JSON(), nullable=False),
            sa.Column('information_gain', sa.Float(), nullable=False),
            sa.Column('duration', sa.Float(), nullable=False),
            sa.Column('resource_cost', sa.Float(), nullable=False),
            sa.Column('reproducibility', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('outcome_class', sa.String(32), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_validation_outcomes_validation', 'validation_outcomes', ['validation_id'])
        op.create_index('ix_validation_outcomes_objective', 'validation_outcomes', ['objective_id'])
        op.create_index('ix_validation_outcomes_project', 'validation_outcomes', ['project_id'])
        op.create_index('ix_validation_outcomes_control', 'validation_outcomes', ['control_id'])

    # 2. evidence_value_records
    if 'evidence_value_records' not in existing_tables:
        op.create_table(
            'evidence_value_records',
            sa.Column('record_id', sa.String(64), primary_key=True),
            sa.Column('evidence_id', sa.String(64), nullable=False),
            sa.Column('outcome_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('source', sa.String(64), nullable=False),
            sa.Column('value_class', sa.String(32), nullable=False),
            sa.Column('independence_type', sa.String(32), nullable=False),
            sa.Column('information_gain', sa.Float(), nullable=False),
            sa.Column('coverage_gain', sa.Float(), nullable=False),
            sa.Column('uncertainty_reduction', sa.Float(), nullable=False),
            sa.Column('reusability', sa.Float(), nullable=False),
            sa.Column('freshness', sa.Float(), nullable=False),
            sa.Column('specificity', sa.Float(), nullable=False),
            sa.Column('reproducibility', sa.Float(), nullable=False),
            sa.Column('is_redundant', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_evidence_value_evidence', 'evidence_value_records', ['evidence_id'])
        op.create_index('ix_evidence_value_outcome', 'evidence_value_records', ['outcome_id'])
        op.create_index('ix_evidence_value_objective', 'evidence_value_records', ['objective_id'])

    # 3. assurance_quality_records
    if 'assurance_quality_records' not in existing_tables:
        op.create_table(
            'assurance_quality_records',
            sa.Column('quality_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('quality_state', sa.String(32), nullable=False),
            sa.Column('evidence_strength', sa.Float(), nullable=False),
            sa.Column('evidence_freshness', sa.Float(), nullable=False),
            sa.Column('evidence_diversity', sa.Float(), nullable=False),
            sa.Column('reproducibility', sa.Float(), nullable=False),
            sa.Column('coverage', sa.Float(), nullable=False),
            sa.Column('validation_effectiveness', sa.Float(), nullable=False),
            sa.Column('contradiction_level', sa.Float(), nullable=False),
            sa.Column('traceability', sa.Float(), nullable=False),
            sa.Column('dimensions_breakdown', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_quality_objective', 'assurance_quality_records', ['objective_id'])
        op.create_index('ix_assurance_quality_project', 'assurance_quality_records', ['project_id'])
        op.create_index('ix_assurance_quality_control', 'assurance_quality_records', ['control_id'])

    # 4. validation_effectiveness
    if 'validation_effectiveness' not in existing_tables:
        op.create_table(
            'validation_effectiveness',
            sa.Column('effectiveness_id', sa.String(64), primary_key=True),
            sa.Column('strategy_id', sa.String(64), nullable=False),
            sa.Column('validation_id', sa.String(64), nullable=False),
            sa.Column('expected_information_gain', sa.Float(), nullable=False),
            sa.Column('actual_information_gain', sa.Float(), nullable=False),
            sa.Column('expected_cost', sa.Float(), nullable=False),
            sa.Column('actual_cost', sa.Float(), nullable=False),
            sa.Column('expected_duration', sa.Float(), nullable=False),
            sa.Column('actual_duration', sa.Float(), nullable=False),
            sa.Column('prediction_accuracy', sa.Float(), nullable=False),
            sa.Column('efficiency_ratio', sa.Float(), nullable=False),
            sa.Column('human_review_delay_seconds', sa.Float(), nullable=True),
            sa.Column('is_bottleneck', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_val_eff_strategy', 'validation_effectiveness', ['strategy_id'])
        op.create_index('ix_val_eff_validation', 'validation_effectiveness', ['validation_id'])

    # 5. strategy_effectiveness_history
    if 'strategy_effectiveness_history' not in existing_tables:
        op.create_table(
            'strategy_effectiveness_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('strategy_id', sa.String(64), nullable=False),
            sa.Column('control_type', sa.String(64), nullable=False),
            sa.Column('environment_tier', sa.String(64), nullable=False),
            sa.Column('architecture_type', sa.String(64), nullable=True),
            sa.Column('attempt_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('successful_outcomes', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('inconclusive_outcomes', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blocked_outcomes', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('average_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('average_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('average_duration', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('is_degraded', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_strat_eff_strategy', 'strategy_effectiveness_history', ['strategy_id'])
        op.create_index('ix_strat_eff_ctrl_type', 'strategy_effectiveness_history', ['control_type'])

    # 6. coverage_effectiveness
    if 'coverage_effectiveness' not in existing_tables:
        op.create_table(
            'coverage_effectiveness',
            sa.Column('coverage_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('objective_coverage_ratio', sa.Float(), nullable=False),
            sa.Column('evidence_coverage_ratio', sa.Float(), nullable=False),
            sa.Column('freshness_coverage_ratio', sa.Float(), nullable=False),
            sa.Column('control_coverage_ratio', sa.Float(), nullable=False),
            sa.Column('change_coverage_ratio', sa.Float(), nullable=False),
            sa.Column('validation_diversity_score', sa.Float(), nullable=False),
            sa.Column('change_gaps_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('redundant_coverage_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('is_imbalanced', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('is_concentrated', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_cov_eff_project', 'coverage_effectiveness', ['project_id'])

    # 7. validation_latency
    if 'validation_latency' not in existing_tables:
        op.create_table(
            'validation_latency',
            sa.Column('latency_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('detection_latency_seconds', sa.Float(), nullable=True),
            sa.Column('validation_latency_seconds', sa.Float(), nullable=True),
            sa.Column('recovery_latency_seconds', sa.Float(), nullable=True),
            sa.Column('policy_allowed_seconds', sa.Float(), nullable=False),
            sa.Column('policy_alignment', sa.String(32), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_val_lat_objective', 'validation_latency', ['objective_id'])
        op.create_index('ix_val_lat_project', 'validation_latency', ['project_id'])
        op.create_index('ix_val_lat_control', 'validation_latency', ['control_id'])

    # 8. assurance_decay
    if 'assurance_decay' not in existing_tables:
        op.create_table(
            'assurance_decay',
            sa.Column('decay_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('freshness_state', sa.String(32), nullable=False),
            sa.Column('age_hours', sa.Float(), nullable=False),
            sa.Column('time_to_stale_hours', sa.Float(), nullable=False),
            sa.Column('time_to_expiry_hours', sa.Float(), nullable=False),
            sa.Column('observed_decay_rate', sa.Float(), nullable=False),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ass_decay_objective', 'assurance_decay', ['objective_id'])
        op.create_index('ix_ass_decay_control', 'assurance_decay', ['control_id'])

    # 9. contradiction_lifecycles
    if 'contradiction_lifecycles' not in existing_tables:
        op.create_table(
            'contradiction_lifecycles',
            sa.Column('contradiction_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('first_detected_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('duration_seconds', sa.Float(), nullable=True),
            sa.Column('resolution_method', sa.String(64), nullable=True),
            sa.Column('validation_attempts_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('conflicting_evidence_refs', sa.JSON(), nullable=False),
            sa.Column('details', sa.JSON(), nullable=True),
        )
        op.create_index('ix_contra_objective', 'contradiction_lifecycles', ['objective_id'])
        op.create_index('ix_contra_control', 'contradiction_lifecycles', ['control_id'])

    # 10. assurance_recovery
    if 'assurance_recovery' not in existing_tables:
        op.create_table(
            'assurance_recovery',
            sa.Column('recovery_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('degraded_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('remediated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('recovered_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('time_to_recovery_seconds', sa.Float(), nullable=True),
            sa.Column('validation_effort_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recovery_evidence_refs', sa.JSON(), nullable=False),
        )
        op.create_index('ix_recov_objective', 'assurance_recovery', ['objective_id'])
        op.create_index('ix_recov_control', 'assurance_recovery', ['control_id'])

    # 11. optimization_feedback
    if 'optimization_feedback' not in existing_tables:
        op.create_table(
            'optimization_feedback',
            sa.Column('feedback_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('strategy_id', sa.String(64), nullable=True),
            sa.Column('policy_type', sa.String(32), nullable=False),
            sa.Column('recommended_strategy_order', sa.JSON(), nullable=False),
            sa.Column('recommended_weight_adjustments', sa.JSON(), nullable=False),
            sa.Column('coverage_gap_objectives', sa.JSON(), nullable=False),
            sa.Column('saturated_objectives', sa.JSON(), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_opt_fb_project', 'optimization_feedback', ['project_id'])


def downgrade() -> None:
    op.drop_table('optimization_feedback')
    op.drop_table('assurance_recovery')
    op.drop_table('contradiction_lifecycles')
    op.drop_table('assurance_decay')
    op.drop_table('validation_latency')
    op.drop_table('coverage_effectiveness')
    op.drop_table('strategy_effectiveness_history')
    op.drop_table('validation_effectiveness')
    op.drop_table('assurance_quality_records')
    op.drop_table('evidence_value_records')
    op.drop_table('validation_outcomes')

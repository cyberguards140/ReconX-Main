"""Phase 91: Continuous Security Assurance Optimization, Validation Prioritization & Adaptive Coverage Engine.

Revision ID: 91a1b2c3d4e5
Revises: 90a1b2c3d4e5
Create Date: 2026-09-17 07:15:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '91a1b2c3d4e5'
down_revision = '90a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_objectives
    if 'assurance_objectives' not in existing_tables:
        op.create_table(
            'assurance_objectives',
            sa.Column('objective_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), nullable=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('name', sa.String(255), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('scope', sa.JSON(), nullable=False),
            sa.Column('validation_method', sa.String(64), nullable=False),
            sa.Column('required_evidence', sa.JSON(), nullable=False),
            sa.Column('freshness_requirement_hours', sa.Integer(), nullable=False, server_default='72'),
            sa.Column('policy', sa.JSON(), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='UNASSESSED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_objectives_portfolio', 'assurance_objectives', ['portfolio_id'])
        op.create_index('ix_assurance_objectives_project', 'assurance_objectives', ['project_id'])
        op.create_index('ix_assurance_objectives_control', 'assurance_objectives', ['control_id'])

    # 2. assurance_uncertainty
    if 'assurance_uncertainty' not in existing_tables:
        op.create_table(
            'assurance_uncertainty',
            sa.Column('uncertainty_id', sa.String(64), primary_key=True),
            sa.Column('scope_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=True),
            sa.Column('asset_id', sa.String(64), nullable=True),
            sa.Column('uncertainty_type', sa.String(64), nullable=False),
            sa.Column('evidence_state', sa.String(64), nullable=False),
            sa.Column('freshness', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_uncertainty_project', 'assurance_uncertainty', ['project_id'])
        op.create_index('ix_assurance_uncertainty_control', 'assurance_uncertainty', ['control_id'])

    # 3. validation_opportunities
    if 'validation_opportunities' not in existing_tables:
        op.create_table(
            'validation_opportunities',
            sa.Column('opportunity_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('control_id', sa.String(64), nullable=True),
            sa.Column('scope', sa.JSON(), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('priority_class', sa.String(32), nullable=False),
            sa.Column('priority_factors', sa.JSON(), nullable=False),
            sa.Column('expected_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('authorization_state', sa.String(32), nullable=False, server_default='REQUIRES_APPROVAL'),
            sa.Column('freshness_state', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('historical_effectiveness', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('recommended_action', sa.String(255), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_validation_opps_obj', 'validation_opportunities', ['objective_id'])
        op.create_index('ix_validation_opps_proj', 'validation_opportunities', ['project_id'])

    # 4. validation_plans
    if 'validation_plans' not in existing_tables:
        op.create_table(
            'validation_plans',
            sa.Column('plan_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), nullable=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('optimization_mode', sa.String(32), nullable=False, server_default='ASSURANCE_FIRST'),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='DRAFT'),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('expected_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('authorization_summary', sa.JSON(), nullable=False),
            sa.Column('selection_reasons', sa.JSON(), nullable=False),
            sa.Column('deferred_reasons', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_validation_plans_portfolio', 'validation_plans', ['portfolio_id'])
        op.create_index('ix_validation_plans_project', 'validation_plans', ['project_id'])

    # 5. validation_plan_items
    if 'validation_plan_items' not in existing_tables:
        op.create_table(
            'validation_plan_items',
            sa.Column('item_id', sa.String(64), primary_key=True),
            sa.Column('plan_id', sa.String(64), sa.ForeignKey('validation_plans.plan_id', ondelete='CASCADE'), nullable=False),
            sa.Column('opportunity_id', sa.String(64), nullable=False),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('order_index', sa.Integer(), nullable=False),
            sa.Column('bundle_id', sa.String(64), nullable=True),
            sa.Column('dependencies', sa.JSON(), nullable=False),
            sa.Column('validation_method', sa.String(64), nullable=False),
            sa.Column('estimated_duration_seconds', sa.Float(), nullable=False, server_default='60.0'),
            sa.Column('expected_evidence', sa.JSON(), nullable=False),
            sa.Column('authorization_status', sa.String(32), nullable=False, server_default='REQUIRES_APPROVAL'),
            sa.Column('execution_status', sa.String(32), nullable=False, server_default='PENDING'),
            sa.Column('failure_classification', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_validation_plan_items_plan', 'validation_plan_items', ['plan_id'])

    # 6. validation_schedule
    if 'validation_schedule' not in existing_tables:
        op.create_table(
            'validation_schedule',
            sa.Column('schedule_id', sa.String(64), primary_key=True),
            sa.Column('plan_id', sa.String(64), nullable=True),
            sa.Column('item_id', sa.String(64), nullable=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('schedule_window', sa.String(32), nullable=False, server_default='SCHEDULED'),
            sa.Column('scheduled_for', sa.DateTime(timezone=True), nullable=True),
            sa.Column('capacity_allocated', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='SCHEDULED'),
            sa.Column('selection_reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_validation_schedule_project', 'validation_schedule', ['project_id'])

    # 7. validation_efficiency
    if 'validation_efficiency' not in existing_tables:
        op.create_table(
            'validation_efficiency',
            sa.Column('efficiency_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('validation_method', sa.String(64), nullable=False),
            sa.Column('validation_duration_seconds', sa.Float(), nullable=False),
            sa.Column('resources_used', sa.JSON(), nullable=False),
            sa.Column('evidence_generated_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('uncertainty_before', sa.Float(), nullable=False),
            sa.Column('uncertainty_after', sa.Float(), nullable=False),
            sa.Column('uncertainty_reduction', sa.Float(), nullable=False),
            sa.Column('validation_cost', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('efficiency_metric', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('saturation_state', sa.String(32), nullable=False, server_default='NORMAL'),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_validation_eff_obj', 'validation_efficiency', ['objective_id'])
        op.create_index('ix_validation_eff_ctrl', 'validation_efficiency', ['control_id'])

    # 8. recommendation_history
    if 'recommendation_history' not in existing_tables:
        op.create_table(
            'recommendation_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('plan_id', sa.String(64), nullable=False),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('action', sa.String(32), nullable=False),
            sa.Column('plan_snapshot', sa.JSON(), nullable=False),
            sa.Column('human_modifications', sa.JSON(), nullable=True),
            sa.Column('operator_id', sa.String(64), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_rec_history_plan', 'recommendation_history', ['plan_id'])

    # 9. assurance_deltas
    if 'assurance_deltas' not in existing_tables:
        op.create_table(
            'assurance_deltas',
            sa.Column('delta_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('assurance_before', sa.String(64), nullable=False),
            sa.Column('assurance_after', sa.String(64), nullable=False),
            sa.Column('outcome_class', sa.String(32), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_deltas_obj', 'assurance_deltas', ['objective_id'])
        op.create_index('ix_assurance_deltas_proj', 'assurance_deltas', ['project_id'])
        op.create_index('ix_assurance_deltas_ctrl', 'assurance_deltas', ['control_id'])

    # 10. evidence_deltas
    if 'evidence_deltas' not in existing_tables:
        op.create_table(
            'evidence_deltas',
            sa.Column('delta_id', sa.String(64), primary_key=True),
            sa.Column('validation_id', sa.String(64), nullable=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('new_evidence', sa.JSON(), nullable=False),
            sa.Column('updated_evidence', sa.JSON(), nullable=False),
            sa.Column('invalidated_evidence', sa.JSON(), nullable=False),
            sa.Column('unchanged_evidence', sa.JSON(), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_evidence_deltas_obj', 'evidence_deltas', ['objective_id'])


def downgrade() -> None:
    op.drop_table('evidence_deltas')
    op.drop_table('assurance_deltas')
    op.drop_table('recommendation_history')
    op.drop_table('validation_efficiency')
    op.drop_table('validation_schedule')
    op.drop_table('validation_plan_items')
    op.drop_table('validation_plans')
    op.drop_table('validation_opportunities')
    op.drop_table('assurance_uncertainty')
    op.drop_table('assurance_objectives')

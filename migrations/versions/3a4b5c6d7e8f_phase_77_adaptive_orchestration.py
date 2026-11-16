"""Phase 77: Continuous Investigation Orchestration, Adaptive Scan Planning & Evidence-Driven Validation (HAIO).

Revision ID: 3a4b5c6d7e8f
Revises: 2a3b4c5d6e7f
Create Date: 2026-09-14 11:30:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '3a4b5c6d7e8f'
down_revision = '2a3b4c5d6e7f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Determine JSON type based on dialect
    is_postgres = bind.dialect.name == 'postgresql'
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_postgres else sa.JSON()

    # 1. haio_investigation_plans
    if 'haio_investigation_plans' not in existing_tables:
        op.create_table(
            'haio_investigation_plans',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('hypothesis_id', sa.String(64), nullable=False),
            sa.Column('target', sa.Text(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('plan_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('evidence_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('stop_condition', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. haio_investigation_actions
    if 'haio_investigation_actions' not in existing_tables:
        op.create_table(
            'haio_investigation_actions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('plan_id', sa.String(64), sa.ForeignKey('haio_investigation_plans.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('action_type', sa.String(64), nullable=False),
            sa.Column('target', sa.Text(), nullable=False),
            sa.Column('asset', sa.Text(), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('expected_information_gain', sa.Float(), nullable=False),
            sa.Column('risk', sa.String(32), nullable=False, server_default='LOW'),
            sa.Column('cost', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('priority', sa.String(32), nullable=False, server_default='MEDIUM'),
            sa.Column('status', sa.String(32), nullable=False, server_default='PLANNED'),
            sa.Column('skip_reason', sa.Text(), nullable=True),
            sa.Column('plan_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('evidence_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('auth_context', sa.String(64), nullable=False, server_default='anonymous'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. haio_action_dependencies
    if 'haio_action_dependencies' not in existing_tables:
        op.create_table(
            'haio_action_dependencies',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('action_id', sa.String(64), sa.ForeignKey('haio_investigation_actions.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('depends_on_action_id', sa.String(64), sa.ForeignKey('haio_investigation_actions.id', ondelete='CASCADE'), nullable=False),
            sa.Column('dependency_type', sa.String(32), nullable=False, server_default='PREREQUISITE'),
        )

    # 4. haio_planner_decisions
    if 'haio_planner_decisions' not in existing_tables:
        op.create_table(
            'haio_planner_decisions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('investigation_id', sa.String(64), nullable=False, index=True),
            sa.Column('selected_action_id', sa.String(64), nullable=False),
            sa.Column('hypothesis_id', sa.String(64), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('expected_information_gain', sa.Float(), nullable=False),
            sa.Column('uncertainty_reduction', sa.Text(), nullable=False),
            sa.Column('alternatives', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. haio_investigation_budgets
    if 'haio_investigation_budgets' not in existing_tables:
        op.create_table(
            'haio_investigation_budgets',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('scope_type', sa.String(32), nullable=False),
            sa.Column('scope_id', sa.String(64), nullable=False, index=True),
            sa.Column('requests_budget', sa.Integer(), nullable=False, server_default='100'),
            sa.Column('requests_consumed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('time_budget_seconds', sa.Float(), nullable=False, server_default='300.0'),
            sa.Column('time_consumed_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('concurrency_budget', sa.Integer(), nullable=False, server_default='3'),
            sa.Column('verification_budget', sa.Integer(), nullable=False, server_default='10'),
            sa.Column('verification_consumed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. haio_action_attempts
    if 'haio_action_attempts' not in existing_tables:
        op.create_table(
            'haio_action_attempts',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('action_id', sa.String(64), sa.ForeignKey('haio_investigation_actions.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('attempt_number', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('error_type', sa.String(32), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('execution_time_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. haio_orchestrator_events
    if 'haio_orchestrator_events' not in existing_tables:
        op.create_table(
            'haio_orchestrator_events',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('event_type', sa.String(64), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('investigation_id', sa.String(64), nullable=True),
            sa.Column('payload', json_type, nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. haio_evidence_versions
    if 'haio_evidence_versions' not in existing_tables:
        op.create_table(
            'haio_evidence_versions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('target', sa.Text(), nullable=False, unique=True),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('last_mutated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. haio_confidence_history
    if 'haio_confidence_history' not in existing_tables:
        op.create_table(
            'haio_confidence_history',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('investigation_id', sa.String(64), nullable=False, index=True),
            sa.Column('hypothesis_id', sa.String(64), nullable=False, index=True),
            sa.Column('old_confidence', sa.Float(), nullable=False),
            sa.Column('new_confidence', sa.Float(), nullable=False),
            sa.Column('delta', sa.Float(), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('trigger_evidence_id', sa.String(64), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    # Drop in reverse dependency order
    op.drop_table('haio_confidence_history')
    op.drop_table('haio_evidence_versions')
    op.drop_table('haio_orchestrator_events')
    op.drop_table('haio_action_attempts')
    op.drop_table('haio_investigation_budgets')
    op.drop_table('haio_planner_decisions')
    op.drop_table('haio_action_dependencies')
    op.drop_table('haio_investigation_actions')
    op.drop_table('haio_investigation_plans')

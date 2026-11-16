"""Phase 84: Cross-Target Security Intelligence, Campaign Orchestration & Environment-Level Exposure Analysis (HEIE & HSCO).

Revision ID: a0b1c2d3e4f5
Revises: 9a0b1c2d3e4f
Create Date: 2026-09-14 19:40:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a0b1c2d3e4f5'
down_revision = '9a0b1c2d3e4f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. environments
    if 'environments' not in existing_tables:
        op.create_table(
            'environments',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('description', sa.Text(), nullable=False, server_default=''),
            sa.Column('owner', sa.String(64), nullable=False, server_default='system'),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('policy_reference', sa.String(128), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. environment_memberships
    if 'environment_memberships' not in existing_tables:
        op.create_table(
            'environment_memberships',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('environment_id', sa.String(64), sa.ForeignKey('environments.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('role', sa.String(32), nullable=False, server_default='TARGET'),
            sa.Column('joined_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. environment_relationships
    if 'environment_relationships' not in existing_tables:
        op.create_table(
            'environment_relationships',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('environment_id', sa.String(64), sa.ForeignKey('environments.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('source_entity_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_entity_id', sa.String(64), nullable=False, index=True),
            sa.Column('relationship_type', sa.String(64), nullable=False, index=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='OBSERVED'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. environment_snapshots
    if 'environment_snapshots' not in existing_tables:
        op.create_table(
            'environment_snapshots',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('environment_id', sa.String(64), sa.ForeignKey('environments.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('posture_score', sa.Float(), nullable=False, server_default='100.0'),
            sa.Column('risk_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('coverage', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('unknown_surface_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('dimensions_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('captured_at', sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
        )

    # 5. cross_target_campaigns
    if 'cross_target_campaigns' not in existing_tables:
        op.create_table(
            'cross_target_campaigns',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('environment_id', sa.String(64), sa.ForeignKey('environments.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('objective', sa.String(64), nullable=False, index=True, server_default='ATTACK_SURFACE_COVERAGE'),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='PLANNED'),
            sa.Column('priority', sa.String(16), nullable=False, server_default='P1'),
            sa.Column('budget_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('scope_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('policy_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. campaign_targets
    if 'campaign_targets' not in existing_tables:
        op.create_table(
            'campaign_targets',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('campaign_id', sa.String(64), sa.ForeignKey('cross_target_campaigns.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('authorization_status', sa.String(32), nullable=False, server_default='AUTHORIZED'),
            sa.Column('budget_requests_allocated', sa.Integer(), nullable=False, server_default='100'),
            sa.Column('budget_requests_consumed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='PENDING'),
        )

    # 7. campaign_orchestration_tasks
    if 'campaign_orchestration_tasks' not in existing_tables:
        op.create_table(
            'campaign_orchestration_tasks',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('campaign_id', sa.String(64), sa.ForeignKey('cross_target_campaigns.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('task_type', sa.String(64), nullable=False),
            sa.Column('priority', sa.String(16), nullable=False, server_default='P1'),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='PENDING'),
            sa.Column('payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('result_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('dispatched_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 8. campaign_dependencies
    if 'campaign_dependencies' not in existing_tables:
        op.create_table(
            'campaign_dependencies',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('campaign_id', sa.String(64), sa.ForeignKey('cross_target_campaigns.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('task_id', sa.String(64), sa.ForeignKey('campaign_orchestration_tasks.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('depends_on_task_id', sa.String(64), sa.ForeignKey('campaign_orchestration_tasks.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('dependency_type', sa.String(32), nullable=False, server_default='COMPLETION'),
        )

    # 9. campaign_orchestration_checkpoints
    if 'campaign_orchestration_checkpoints' not in existing_tables:
        op.create_table(
            'campaign_orchestration_checkpoints',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('campaign_id', sa.String(64), sa.ForeignKey('cross_target_campaigns.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('checkpoint_number', sa.Integer(), nullable=False),
            sa.Column('state_hash', sa.String(64), nullable=False),
            sa.Column('completed_tasks_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('pending_tasks_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 10. campaign_audit_events
    if 'campaign_audit_events' not in existing_tables:
        op.create_table(
            'campaign_audit_events',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('campaign_id', sa.String(64), sa.ForeignKey('cross_target_campaigns.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('event_type', sa.String(64), nullable=False, index=True),
            sa.Column('actor', sa.String(64), nullable=False, server_default='system'),
            sa.Column('rationale', sa.Text(), nullable=True),
            sa.Column('payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
        )

    # 11. campaign_decisions
    if 'campaign_decisions' not in existing_tables:
        op.create_table(
            'campaign_decisions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('campaign_id', sa.String(64), sa.ForeignKey('cross_target_campaigns.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('trigger_event_id', sa.String(64), nullable=True),
            sa.Column('decision_type', sa.String(64), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('affected_targets_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Drop in exact reverse dependency order
    tables_to_drop = [
        'campaign_decisions',
        'campaign_audit_events',
        'campaign_orchestration_checkpoints',
        'campaign_dependencies',
        'campaign_orchestration_tasks',
        'campaign_targets',
        'cross_target_campaigns',
        'environment_snapshots',
        'environment_relationships',
        'environment_memberships',
        'environments',
    ]

    for tbl in tables_to_drop:
        if tbl in existing_tables:
            op.drop_table(tbl)

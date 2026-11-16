"""Phase 49: Continuous Validation Orchestration & Security Verification Scheduling

Revision ID: c6d7e8f9a0b1
Revises: b5c6d7e8f9a0
Create Date: 2026-09-12 23:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c6d7e8f9a0b1'
down_revision = 'b5c6d7e8f9a0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Update validation_plans with Phase 49 columns
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_columns = [col['name'] for col in inspector.get_columns('validation_plans')]

    with op.batch_alter_table('validation_plans') as batch_op:
        batch_op.alter_column('project_id', existing_type=sa.String(length=36), nullable=True)
        batch_op.alter_column('name', existing_type=sa.String(length=255), nullable=True)

    cols_to_add = [
        ('organization_id', sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default')),
        ('source_requirement_id', sa.Column('source_requirement_id', sa.String(length=64), nullable=False, server_default='')),
        ('target_type', sa.Column('target_type', sa.String(length=64), nullable=False, server_default='SECURITY_CASE')),
        ('target_id', sa.Column('target_id', sa.String(length=255), nullable=False, server_default='')),
        ('security_property', sa.Column('security_property', sa.String(length=255), nullable=False, server_default='AUTHORIZATION')),
        ('scope', sa.Column('scope', sa.String(length=255), nullable=False, server_default='*')),
        ('environment', sa.Column('environment', sa.String(length=64), nullable=False, server_default='production')),
        ('version', sa.Column('version', sa.String(length=64), nullable=False, server_default='1.0.0')),
        ('objective', sa.Column('objective', sa.Text(), nullable=False, server_default='')),
        ('validation_type', sa.Column('validation_type', sa.String(length=64), nullable=False, server_default='TARGETED_SECURITY_TEST')),
        ('scheduling_class', sa.Column('scheduling_class', sa.String(length=32), nullable=False, server_default='STANDARD')),
        ('plan_version', sa.Column('plan_version', sa.Integer(), nullable=False, server_default='1')),
        ('prerequisites_json', sa.Column('prerequisites_json', sa.Text(), nullable=False, server_default='[]')),
        ('validation_steps_json', sa.Column('validation_steps_json', sa.Text(), nullable=False, server_default='[]')),
        ('completion_conditions_json', sa.Column('completion_conditions_json', sa.Text(), nullable=False, server_default='{}')),
        ('evidence_requirements_json', sa.Column('evidence_requirements_json', sa.Text(), nullable=False, server_default='[]')),
        ('authorization_context_json', sa.Column('authorization_context_json', sa.Text(), nullable=False, server_default='{}')),
        ('reasons_json', sa.Column('reasons_json', sa.Text(), nullable=False, server_default='[]')),
        ('caused_by_json', sa.Column('caused_by_json', sa.Text(), nullable=False, server_default='[]')),
        ('superseded_by_plan_id', sa.Column('superseded_by_plan_id', sa.String(length=64), nullable=True)),
        ('scheduled_at', sa.Column('scheduled_at', sa.DateTime(timezone=True), nullable=True)),
        ('due_at', sa.Column('due_at', sa.DateTime(timezone=True), nullable=True)),
        ('metadata_json', sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}')),
    ]

    for col_name, col_obj in cols_to_add:
        if col_name not in existing_columns:
            op.add_column('validation_plans', col_obj)

    # Add indices on validation_plans if not existing
    existing_indices = [idx['name'] for idx in inspector.get_indexes('validation_plans')]
    if 'ix_validation_plans_org' not in existing_indices:
        op.create_index('ix_validation_plans_org', 'validation_plans', ['organization_id'])
    if 'ix_validation_plans_source_req' not in existing_indices:
        op.create_index('ix_validation_plans_source_req', 'validation_plans', ['source_requirement_id'])
    if 'ix_validation_plans_target' not in existing_indices:
        op.create_index('ix_validation_plans_target', 'validation_plans', ['target_id'])
    if 'ix_validation_plans_property' not in existing_indices:
        op.create_index('ix_validation_plans_property', 'validation_plans', ['security_property'])
    if 'ix_validation_plans_scheduling' not in existing_indices:
        op.create_index('ix_validation_plans_scheduling', 'validation_plans', ['scheduling_class'])

    # 2. validation_plan_steps
    existing_tables = inspector.get_table_names()
    if 'validation_plan_steps' not in existing_tables:
        op.create_table(
            'validation_plan_steps',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('step_id', sa.String(length=64), nullable=False),
            sa.Column('plan_id', sa.String(length=64), nullable=False),
            sa.Column('plan_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('order_index', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('name', sa.String(length=128), nullable=False),
            sa.Column('step_type', sa.String(length=64), nullable=False, server_default='SECURITY_TEST'),
            sa.Column('objective', sa.Text(), nullable=False, server_default=''),
            sa.Column('input_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('required_capability', sa.String(length=128), nullable=False, server_default='targeted_probe'),
            sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
            sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
            sa.Column('dependencies_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('timeout_seconds', sa.Integer(), nullable=False, server_default='300'),
            sa.Column('retry_policy_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('evidence_output_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('completion_condition_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='PENDING'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        )
        op.create_index('ix_validation_plan_steps_step_id', 'validation_plan_steps', ['step_id'], unique=True)
        op.create_index('ix_validation_plan_steps_plan_id', 'validation_plan_steps', ['plan_id'])
        op.create_index('ix_validation_plan_steps_status', 'validation_plan_steps', ['status'])

    # 3. validation_plan_dependencies
    if 'validation_plan_dependencies' not in existing_tables:
        op.create_table(
            'validation_plan_dependencies',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('upstream_plan_id', sa.String(length=64), nullable=False),
            sa.Column('downstream_plan_id', sa.String(length=64), nullable=False),
            sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
            sa.Column('dependency_type', sa.String(length=32), nullable=False, server_default='PREREQUISITE'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        )
        op.create_index('ix_val_plan_dep_upstream', 'validation_plan_dependencies', ['upstream_plan_id'])
        op.create_index('ix_val_plan_dep_downstream', 'validation_plan_dependencies', ['downstream_plan_id'])
        op.create_index('ix_val_plan_dep_org', 'validation_plan_dependencies', ['organization_id'])

    # 4. validation_plan_versions
    if 'validation_plan_versions' not in existing_tables:
        op.create_table(
            'validation_plan_versions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('version_id', sa.String(length=64), nullable=False),
            sa.Column('plan_id', sa.String(length=64), nullable=False),
            sa.Column('plan_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('snapshot_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('actor', sa.String(length=128), nullable=False, server_default='system'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        )
        op.create_index('ix_validation_plan_versions_vid', 'validation_plan_versions', ['version_id'], unique=True)
        op.create_index('ix_validation_plan_versions_pid', 'validation_plan_versions', ['plan_id'])

    # 5. validation_executions
    if 'validation_executions' not in existing_tables:
        op.create_table(
            'validation_executions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('execution_id', sa.String(length=64), nullable=False),
            sa.Column('plan_id', sa.String(length=64), nullable=False),
            sa.Column('plan_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
            sa.Column('project_id', sa.String(length=36), nullable=True),
            sa.Column('target_type', sa.String(length=64), nullable=False, server_default='SECURITY_CASE'),
            sa.Column('target_id', sa.String(length=255), nullable=False),
            sa.Column('target_version', sa.String(length=64), nullable=False, server_default='1.0.0'),
            sa.Column('scope_snapshot', sa.String(length=255), nullable=False, server_default='*'),
            sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
            sa.Column('worker_id', sa.String(length=128), nullable=True),
            sa.Column('trace_id', sa.String(length=64), nullable=True),
            sa.Column('execution_context_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('execution_status', sa.String(length=32), nullable=False, server_default='PENDING'),
            sa.Column('validation_result', sa.String(length=32), nullable=False, server_default='PENDING'),
            sa.Column('evidence_status', sa.String(length=32), nullable=False, server_default='PENDING'),
            sa.Column('case_update_status', sa.String(length=32), nullable=False, server_default='PENDING'),
            sa.Column('overall_status', sa.String(length=32), nullable=False, server_default='RUNNING'),
            sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('output_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        )
        op.create_index('ix_validation_executions_eid', 'validation_executions', ['execution_id'], unique=True)
        op.create_index('ix_validation_executions_pid', 'validation_executions', ['plan_id'])
        op.create_index('ix_validation_executions_org', 'validation_executions', ['organization_id'])
        op.create_index('ix_validation_executions_status', 'validation_executions', ['overall_status'])

    # 6. validation_execution_events
    if 'validation_execution_events' not in existing_tables:
        op.create_table(
            'validation_execution_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('event_id', sa.String(length=64), nullable=False),
            sa.Column('execution_id', sa.String(length=64), nullable=False),
            sa.Column('plan_id', sa.String(length=64), nullable=False),
            sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
            sa.Column('event_type', sa.String(length=64), nullable=False),
            sa.Column('actor', sa.String(length=128), nullable=False, server_default='system'),
            sa.Column('payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        )
        op.create_index('ix_val_exec_events_event_id', 'validation_execution_events', ['event_id'], unique=True)
        op.create_index('ix_val_exec_events_exec_id', 'validation_execution_events', ['execution_id'])
        op.create_index('ix_val_exec_events_plan_id', 'validation_execution_events', ['plan_id'])


def downgrade() -> None:
    op.drop_table('validation_execution_events')
    op.drop_table('validation_executions')
    op.drop_table('validation_plan_versions')
    op.drop_table('validation_plan_dependencies')
    op.drop_table('validation_plan_steps')

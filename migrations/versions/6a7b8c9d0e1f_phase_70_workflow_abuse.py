"""Phase 70: API Abuse & Business Workflow Research Engine Database Migration.

Revision ID: 6a7b8c9d0e1f
Revises: 5f6a7b8c9d0e
Create Date: 2026-09-13 23:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6a7b8c9d0e1f'
down_revision = '5f6a7b8c9d0e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. workflow_abuse_definitions
    if 'workflow_abuse_definitions' not in existing_tables:
        op.create_table(
            'workflow_abuse_definitions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('workflow_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('name', sa.String(length=256), nullable=False),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('definition_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. workflow_abuse_operations
    if 'workflow_abuse_operations' not in existing_tables:
        op.create_table(
            'workflow_abuse_operations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('operation_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('workflow_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('endpoint', sa.String(length=512), nullable=False, index=True),
            sa.Column('method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('operation_type', sa.String(length=32), nullable=False, server_default='READ'),
            sa.Column('safety_class', sa.String(length=32), nullable=False, server_default='SAFE_READ'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. workflow_abuse_candidates
    if 'workflow_abuse_candidates' not in existing_tables:
        op.create_table(
            'workflow_abuse_candidates',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('candidate_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('category', sa.String(length=64), nullable=False, index=True),
            sa.Column('title', sa.String(length=256), nullable=False),
            sa.Column('endpoint', sa.String(length=512), nullable=False, index=True),
            sa.Column('method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('epistemic_status', sa.String(length=32), nullable=False, server_default='CANDIDATE', index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. workflow_abuse_experiments
    if 'workflow_abuse_experiments' not in existing_tables:
        op.create_table(
            'workflow_abuse_experiments',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('experiment_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('plan_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('target', sa.String(length=512), nullable=False, index=True),
            sa.Column('mutation_type', sa.String(length=64), nullable=False),
            sa.Column('baseline_status', sa.Integer(), nullable=False),
            sa.Column('mutated_status', sa.Integer(), nullable=False),
            sa.Column('post_condition_status', sa.Integer(), nullable=False),
            sa.Column('differential_summary', sa.Text(), nullable=False, server_default=''),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, server_default=''),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if 'workflow_abuse_experiments' in existing_tables:
        op.drop_table('workflow_abuse_experiments')

    if 'workflow_abuse_candidates' in existing_tables:
        op.drop_table('workflow_abuse_candidates')

    if 'workflow_abuse_operations' in existing_tables:
        op.drop_table('workflow_abuse_operations')

    if 'workflow_abuse_definitions' in existing_tables:
        op.drop_table('workflow_abuse_definitions')

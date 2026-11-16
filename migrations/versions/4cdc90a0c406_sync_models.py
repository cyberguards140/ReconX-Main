"""sync_models

Revision ID: 4cdc90a0c406
Revises: 34cc58beac00
Create Date: 2026-09-04 12:09:29.794023

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4cdc90a0c406'
down_revision: Union[str, Sequence[str], None] = '34cc58beac00'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if 'jobs' not in tables:
        op.create_table('jobs',
            sa.Column('scan_id', sa.String(), nullable=False),
            sa.Column('tool_id', sa.String(length=100), nullable=False),
            sa.Column('status', sa.String(length=20), nullable=False),
            sa.Column('priority', sa.Integer(), nullable=False),
            sa.Column('started_at', sa.DateTime(), nullable=True),
            sa.Column('completed_at', sa.DateTime(), nullable=True),
            sa.Column('exit_code', sa.Integer(), nullable=True),
            sa.Column('error', sa.Text(), nullable=True),
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(['scan_id'], ['scans.id'], ),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index(op.f('ix_jobs_scan_id'), 'jobs', ['scan_id'], unique=False)
        op.create_index(op.f('ix_jobs_status'), 'jobs', ['status'], unique=False)
        op.create_index(op.f('ix_jobs_tool_id'), 'jobs', ['tool_id'], unique=False)

    if 'scan_targets' not in tables:
        op.create_table('scan_targets',
            sa.Column('scan_id', sa.String(), nullable=False),
            sa.Column('target_id', sa.String(), nullable=False),
            sa.Column('id', sa.String(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(['scan_id'], ['scans.id'], ),
            sa.ForeignKeyConstraint(['target_id'], ['targets.id'], ),
            sa.PrimaryKeyConstraint('id')
        )
        op.create_index(op.f('ix_scan_targets_scan_id'), 'scan_targets', ['scan_id'], unique=False)
        op.create_index(op.f('ix_scan_targets_target_id'), 'scan_targets', ['target_id'], unique=False)

    project_cols = [c['name'] for c in inspector.get_columns('projects')] if 'projects' in tables else []
    if 'status' not in project_cols:
        with op.batch_alter_table('projects', schema=None) as batch_op:
            batch_op.add_column(sa.Column('status', sa.String(length=20), server_default='active', nullable=False))
            batch_op.create_index(batch_op.f('ix_projects_status'), ['status'], unique=False)

    scan_cols = [c['name'] for c in inspector.get_columns('scans')] if 'scans' in tables else []
    with op.batch_alter_table('scans', schema=None) as batch_op:
        if 'profile' not in scan_cols:
            batch_op.add_column(sa.Column('profile', sa.String(length=50), server_default='basic', nullable=False))
            batch_op.create_index(batch_op.f('ix_scans_profile'), ['profile'], unique=False)
        if 'error' not in scan_cols:
            batch_op.add_column(sa.Column('error', sa.Text(), nullable=True))

    target_cols = [c['name'] for c in inspector.get_columns('targets')] if 'targets' in tables else []
    with op.batch_alter_table('targets', schema=None) as batch_op:
        if 'normalized_value' not in target_cols:
            batch_op.add_column(sa.Column('normalized_value', sa.String(length=2048), nullable=True))
            batch_op.create_index(batch_op.f('ix_targets_normalized_value'), ['normalized_value'], unique=False)
        if 'in_scope' not in target_cols:
            batch_op.add_column(sa.Column('in_scope', sa.Boolean(), server_default=sa.text('1'), nullable=False))
            batch_op.create_index(batch_op.f('ix_targets_in_scope'), ['in_scope'], unique=False)
        if 'is_scope_rule' not in target_cols:
            batch_op.add_column(sa.Column('is_scope_rule', sa.Boolean(), server_default=sa.text('0'), nullable=False))
            batch_op.create_index(batch_op.f('ix_targets_is_scope_rule'), ['is_scope_rule'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if 'targets' in tables:
        target_cols = [c['name'] for c in inspector.get_columns('targets')]
        target_idxs = [i['name'] for i in inspector.get_indexes('targets')]
        with op.batch_alter_table('targets', schema=None) as batch_op:
            if 'ix_targets_normalized_value' in target_idxs:
                batch_op.drop_index('ix_targets_normalized_value')
            if 'ix_targets_is_scope_rule' in target_idxs:
                batch_op.drop_index('ix_targets_is_scope_rule')
            if 'ix_targets_in_scope' in target_idxs:
                batch_op.drop_index('ix_targets_in_scope')
            if 'normalized_value' in target_cols:
                batch_op.drop_column('normalized_value')
            if 'is_scope_rule' in target_cols:
                batch_op.drop_column('is_scope_rule')
            if 'in_scope' in target_cols:
                batch_op.drop_column('in_scope')

    if 'scans' in tables:
        scan_cols = [c['name'] for c in inspector.get_columns('scans')]
        scan_idxs = [i['name'] for i in inspector.get_indexes('scans')]
        with op.batch_alter_table('scans', schema=None) as batch_op:
            if 'ix_scans_profile' in scan_idxs:
                batch_op.drop_index('ix_scans_profile')
            if 'error' in scan_cols:
                batch_op.drop_column('error')
            if 'profile' in scan_cols:
                batch_op.drop_column('profile')

    if 'projects' in tables:
        project_cols = [c['name'] for c in inspector.get_columns('projects')]
        project_idxs = [i['name'] for i in inspector.get_indexes('projects')]
        with op.batch_alter_table('projects', schema=None) as batch_op:
            if 'ix_projects_status' in project_idxs:
                batch_op.drop_index('ix_projects_status')
            if 'status' in project_cols:
                batch_op.drop_column('status')

    if 'scan_targets' in tables:
        op.drop_table('scan_targets')
    if 'jobs' in tables:
        op.drop_table('jobs')

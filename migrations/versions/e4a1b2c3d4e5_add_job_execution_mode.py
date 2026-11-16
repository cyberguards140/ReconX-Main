"""add_job_execution_mode

Revision ID: e4a1b2c3d4e5
Revises: 4cdc90a0c406
Create Date: 2026-09-04 13:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'e4a1b2c3d4e5'
down_revision: Union[str, Sequence[str], None] = '4cdc90a0c406'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if 'jobs' in tables:
        columns = [c['name'] for c in inspector.get_columns('jobs')]
        if 'execution_mode' not in columns:
            op.add_column('jobs', sa.Column('execution_mode', sa.String(length=50), nullable=False, server_default='native'))
        if 'capability_level' not in columns:
            op.add_column('jobs', sa.Column('capability_level', sa.String(length=50), nullable=False, server_default='full'))
        if 'fallback_reason' not in columns:
            op.add_column('jobs', sa.Column('fallback_reason', sa.Text(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if 'jobs' in tables:
        columns = [c['name'] for c in inspector.get_columns('jobs')]
        if 'fallback_reason' in columns:
            op.drop_column('jobs', 'fallback_reason')
        if 'capability_level' in columns:
            op.drop_column('jobs', 'capability_level')
        if 'execution_mode' in columns:
            op.drop_column('jobs', 'execution_mode')

"""add_job_worker_and_idempotency

Revision ID: f5b2c3d4e5f6
Revises: e4a1b2c3d4e5
Create Date: 2026-09-04 15:35:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'f5b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'e4a1b2c3d4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if 'jobs' in tables:
        columns = [c['name'] for c in inspector.get_columns('jobs')]
        if 'worker_id' not in columns:
            op.add_column('jobs', sa.Column('worker_id', sa.String(length=100), nullable=True))
            op.create_index('ix_jobs_worker_id', 'jobs', ['worker_id'], unique=False)
        if 'idempotency_key' not in columns:
            op.add_column('jobs', sa.Column('idempotency_key', sa.String(length=255), nullable=True))
            op.create_index('ix_jobs_idempotency_key', 'jobs', ['idempotency_key'], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    if 'jobs' in tables:
        columns = [c['name'] for c in inspector.get_columns('jobs')]
        if 'idempotency_key' in columns:
            op.drop_index('ix_jobs_idempotency_key', table_name='jobs')
            op.drop_column('jobs', 'idempotency_key')
        if 'worker_id' in columns:
            op.drop_index('ix_jobs_worker_id', table_name='jobs')
            op.drop_column('jobs', 'worker_id')

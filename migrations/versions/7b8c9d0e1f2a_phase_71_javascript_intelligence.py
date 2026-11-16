"""Phase 71: JavaScript Intelligence Engine Database Migration.

Revision ID: 7b8c9d0e1f2a
Revises: 6a7b8c9d0e1f
Create Date: 2026-09-14 08:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7b8c9d0e1f2a'
down_revision = '6a7b8c9d0e1f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. javascript_assets
    if 'javascript_assets' not in existing_tables:
        op.create_table(
            'javascript_assets',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('asset_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('url', sa.String(length=1024), nullable=False, index=True),
            sa.Column('origin', sa.String(length=256), nullable=False, index=True),
            sa.Column('content_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('size', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('content_type', sa.String(length=128), nullable=False, server_default='application/javascript'),
            sa.Column('source', sa.String(length=64), nullable=False, server_default='script_tag'),
            sa.Column('framework', sa.String(length=64), nullable=False, server_default='UNKNOWN'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('discovered_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('retrieved_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 2. javascript_references
    if 'javascript_references' not in existing_tables:
        op.create_table(
            'javascript_references',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('reference_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('asset_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('reference_type', sa.String(length=32), nullable=False, index=True),
            sa.Column('raw_value', sa.Text(), nullable=False),
            sa.Column('normalized_value', sa.String(length=1024), nullable=False, index=True),
            sa.Column('source_location_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('confidence', sa.String(length=16), nullable=False, server_default='MEDIUM'),
            sa.Column('provenance', sa.String(length=64), nullable=False, server_default='AST_LITERAL'),
            sa.Column('epistemic_status', sa.String(length=32), nullable=False, server_default='OBSERVED_STATIC_REFERENCE'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if 'javascript_references' in existing_tables:
        op.drop_table('javascript_references')

    if 'javascript_assets' in existing_tables:
        op.drop_table('javascript_assets')

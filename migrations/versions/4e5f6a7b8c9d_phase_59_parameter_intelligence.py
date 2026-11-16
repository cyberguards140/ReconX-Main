"""Phase 59: Intelligent Parameter & Behavioral Discovery

Revision ID: 4e5f6a7b8c9d
Revises: 3d4e5f6a7b8c
Create Date: 2026-09-13 21:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4e5f6a7b8c9d'
down_revision = '3d4e5f6a7b8c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. parameter_profiles
    if 'parameter_profiles' not in existing_tables:
        op.create_table(
            'parameter_profiles',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('endpoint_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('scope_id', sa.String(length=64), nullable=False, server_default='default-scope', index=True),
            sa.Column('name', sa.String(length=256), nullable=False, index=True),
            sa.Column('location', sa.String(length=64), nullable=False, index=True),
            sa.Column('param_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('data_type', sa.String(length=64), nullable=False, server_default='string'),
            sa.Column('sample_value', sa.Text(), nullable=False, server_default=''),
            sa.Column('is_hidden', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('is_state_changing', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('is_sensitive', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('influence_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('influences_response', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('influences_authz', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('influences_resource', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('influences_state', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('influences_redirect', sa.Boolean(), nullable=False, server_default=sa.text('false')),
            sa.Column('canonical_id', sa.String(length=512), nullable=False, index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. behavioral_baselines
    if 'behavioral_baselines' not in existing_tables:
        op.create_table(
            'behavioral_baselines',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('endpoint_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('http_method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('status_code', sa.Integer(), nullable=False),
            sa.Column('content_length', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('content_type', sa.String(length=128), nullable=False, server_default=''),
            sa.Column('structural_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('semantic_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('latency_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('headers_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('body_sample', sa.Text(), nullable=False, server_default=''),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. parameter_reflections
    if 'parameter_reflections' not in existing_tables:
        op.create_table(
            'parameter_reflections',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('parameter_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('endpoint_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('canary', sa.String(length=128), nullable=False, index=True),
            sa.Column('is_reflected', sa.Boolean(), nullable=False, server_default=sa.text('false'), index=True),
            sa.Column('context', sa.String(length=64), nullable=False, server_default='NO_REFLECTION'),
            sa.Column('encoding', sa.String(length=64), nullable=False, server_default='NONE'),
            sa.Column('offset_start', sa.Integer(), nullable=False, server_default='-1'),
            sa.Column('offset_end', sa.Integer(), nullable=False, server_default='-1'),
            sa.Column('reflected_snippet', sa.Text(), nullable=False, server_default=''),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. parameter_differentials
    if 'parameter_differentials' not in existing_tables:
        op.create_table(
            'parameter_differentials',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('parameter_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('endpoint_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('mutation_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('mutation_payload', sa.Text(), nullable=False, server_default=''),
            sa.Column('baseline_status', sa.Integer(), nullable=False),
            sa.Column('variant_status', sa.Integer(), nullable=False),
            sa.Column('status_delta', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('body_distance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('latency_delta_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('differential_significance', sa.String(length=32), nullable=False, server_default='LOW', index=True),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if 'parameter_differentials' in existing_tables:
        op.drop_table('parameter_differentials')
    if 'parameter_reflections' in existing_tables:
        op.drop_table('parameter_reflections')
    if 'behavioral_baselines' in existing_tables:
        op.drop_table('behavioral_baselines')
    if 'parameter_profiles' in existing_tables:
        op.drop_table('parameter_profiles')

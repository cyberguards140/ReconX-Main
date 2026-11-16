"""Phase 72: SPA Route Intelligence & Client-Side Attack-Surface Reconstruction Database Migration.

Revision ID: 8c9d0e1f2a3b
Revises: 7b8c9d0e1f2a
Create Date: 2026-09-14 09:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8c9d0e1f2a3b'
down_revision = '7b8c9d0e1f2a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. spa_routes
    if 'spa_routes' not in existing_tables:
        op.create_table(
            'spa_routes',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('path', sa.String(length=1024), nullable=False, index=True),
            sa.Column('raw_path', sa.String(length=1024), nullable=False),
            sa.Column('normalized_path', sa.String(length=1024), nullable=False, index=True),
            sa.Column('route_type', sa.String(length=32), nullable=False, server_default='STATIC', index=True),
            sa.Column('framework', sa.String(length=64), nullable=False, server_default='UNKNOWN'),
            sa.Column('framework_version', sa.String(length=64), nullable=True),
            sa.Column('parent_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('is_layout', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('is_index', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('reachability_status', sa.String(length=32), nullable=False, server_default='DISCOVERED', index=True),
            sa.Column('required_auth_state', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('epistemic_status', sa.String(length=32), nullable=False, server_default='OBSERVED_STATIC_REFERENCE'),
            sa.Column('scope_type', sa.String(length=32), nullable=False, server_default='FIRST_PARTY'),
            sa.Column('confidence', sa.String(length=16), nullable=False, server_default='HIGH'),
            sa.Column('provenance', sa.String(length=64), nullable=False, server_default='STATIC_AST'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 2. spa_route_parameters
    if 'spa_route_parameters' not in existing_tables:
        op.create_table(
            'spa_route_parameters',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('route_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('name', sa.String(length=128), nullable=False, index=True),
            sa.Column('parameter_type', sa.String(length=32), nullable=False, server_default='PATH'),
            sa.Column('required', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('default_value', sa.String(length=256), nullable=True),
            sa.Column('pattern', sa.String(length=256), nullable=True),
            sa.Column('data_type', sa.String(length=64), nullable=False, server_default='string'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
        )

    # 3. spa_route_guards
    if 'spa_route_guards' not in existing_tables:
        op.create_table(
            'spa_route_guards',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('route_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('guard_type', sa.String(length=32), nullable=False, server_default='UNKNOWN', index=True),
            sa.Column('condition_reference', sa.String(length=256), nullable=False),
            sa.Column('redirect_target', sa.String(length=1024), nullable=True),
            sa.Column('identity_reference', sa.String(length=256), nullable=True),
            sa.Column('permission_reference', sa.String(length=256), nullable=True),
            sa.Column('client_only', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('confidence', sa.String(length=16), nullable=False, server_default='HIGH'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
        )

    # 4. spa_route_dependencies
    if 'spa_route_dependencies' not in existing_tables:
        op.create_table(
            'spa_route_dependencies',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('route_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('target_type', sa.String(length=32), nullable=False, server_default='API'),
            sa.Column('target_endpoint', sa.String(length=1024), nullable=False, index=True),
            sa.Column('http_method', sa.String(length=16), nullable=False, server_default='UNKNOWN'),
            sa.Column('confidence', sa.String(length=16), nullable=False, server_default='STRONG'),
            sa.Column('dataflow_links_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
        )

    # 5. spa_lazy_chunks
    if 'spa_lazy_chunks' not in existing_tables:
        op.create_table(
            'spa_lazy_chunks',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('chunk_url', sa.String(length=1024), nullable=False, index=True),
            sa.Column('import_expression', sa.String(length=512), nullable=False),
            sa.Column('source_asset_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('associated_route_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('confidence', sa.String(length=16), nullable=False, server_default='HIGH'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
        )

    # 6. spa_navigation_edges
    if 'spa_navigation_edges' not in existing_tables:
        op.create_table(
            'spa_navigation_edges',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('source_route_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('target_route_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('edge_type', sa.String(length=32), nullable=False, server_default='PROGRAMMATIC', index=True),
            sa.Column('condition', sa.String(length=256), nullable=True),
            sa.Column('provenance', sa.String(length=64), nullable=False, server_default='ROUTER_CALL'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    for tbl in (
        'spa_navigation_edges',
        'spa_lazy_chunks',
        'spa_route_dependencies',
        'spa_route_guards',
        'spa_route_parameters',
        'spa_routes',
    ):
        if tbl in existing_tables:
            op.drop_table(tbl)

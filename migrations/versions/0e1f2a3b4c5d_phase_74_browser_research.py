"""Phase 74: Controlled Authenticated Browser & Client-Side Research Database Migration.

Revision ID: 0e1f2a3b4c5d
Revises: 9d0e1f2a3b4c
Create Date: 2026-09-14 09:40:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0e1f2a3b4c5d'
down_revision = '9d0e1f2a3b4c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. browser_sessions
    if 'browser_sessions' not in existing_tables:
        op.create_table(
            'browser_sessions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('target_origin', sa.String(length=1024), nullable=False),
            sa.Column('driver_type', sa.String(length=32), nullable=False, server_default='SIMULATED'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='INITIALIZED'),
            sa.Column('identity_id', sa.String(length=64), nullable=False, server_default='anonymous', index=True),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('navigations_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('actions_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('network_events_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('console_events_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('dom_snapshots_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('policy_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 2. browser_contexts
    if 'browser_contexts' not in existing_tables:
        op.create_table(
            'browser_contexts',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('identity_id', sa.String(length=64), nullable=False, server_default='anonymous', index=True),
            sa.Column('user_agent', sa.String(length=512), nullable=False),
            sa.Column('viewport_width', sa.Integer(), nullable=False, server_default='1280'),
            sa.Column('viewport_height', sa.Integer(), nullable=False, server_default='800'),
            sa.Column('cookies_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('local_storage_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('session_storage_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('auth_headers_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 3. browser_pages
    if 'browser_pages' not in existing_tables:
        op.create_table(
            'browser_pages',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('context_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('current_url', sa.String(length=2048), nullable=False, index=True),
            sa.Column('title', sa.String(length=512), nullable=True),
            sa.Column('status_code', sa.Integer(), nullable=False, server_default='200'),
            sa.Column('state_id', sa.String(length=64), nullable=False, server_default='INITIAL'),
            sa.Column('route_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('is_closed', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 4. browser_observations
    if 'browser_observations' not in existing_tables:
        op.create_table(
            'browser_observations',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('context_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('page_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('identity_id', sa.String(length=64), nullable=False, server_default='anonymous', index=True),
            sa.Column('url', sa.String(length=2048), nullable=False, index=True),
            sa.Column('epistemic_status', sa.String(length=32), nullable=False, server_default='BROWSER_OBSERVED'),
            sa.Column('observation_type', sa.String(length=64), nullable=False, server_default='BROWSER_PAGE_VIEW'),
            sa.Column('guard_status', sa.String(length=32), nullable=False, server_default='NO_GUARD'),
            sa.Column('route_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('workflow_edge_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('api_dependency_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('provenance_source', sa.String(length=32), nullable=False, server_default='BROWSER_RUNTIME'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 5. browser_navigation_events
    if 'browser_navigation_events' not in existing_tables:
        op.create_table(
            'browser_navigation_events',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('context_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('page_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('from_url', sa.String(length=2048), nullable=False),
            sa.Column('to_url', sa.String(length=2048), nullable=False, index=True),
            sa.Column('trigger', sa.String(length=32), nullable=False, server_default='DIRECT_URL'),
            sa.Column('status_code', sa.Integer(), nullable=False, server_default='200'),
            sa.Column('epistemic_status', sa.String(length=32), nullable=False, server_default='BROWSER_OBSERVED'),
            sa.Column('route_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('redirect_chain_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 6. browser_network_events
    if 'browser_network_events' not in existing_tables:
        op.create_table(
            'browser_network_events',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('context_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('page_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('url', sa.String(length=2048), nullable=False, index=True),
            sa.Column('method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('resource_type', sa.String(length=32), nullable=False, server_default='OTHER'),
            sa.Column('request_headers_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('request_body_summary', sa.String(length=512), nullable=False, server_default=''),
            sa.Column('response_status', sa.Integer(), nullable=False, server_default='200'),
            sa.Column('response_headers_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('response_body_hash', sa.String(length=64), nullable=False, server_default=''),
            sa.Column('initiator_type', sa.String(length=32), nullable=False, server_default='other'),
            sa.Column('initiator_script_url', sa.String(length=2048), nullable=True),
            sa.Column('initiator_line', sa.Integer(), nullable=True),
            sa.Column('duration_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'browser_network_events',
        'browser_navigation_events',
        'browser_observations',
        'browser_pages',
        'browser_contexts',
        'browser_sessions',
    ]

    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

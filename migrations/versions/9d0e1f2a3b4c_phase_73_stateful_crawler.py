"""Phase 73: Intelligent Stateful Web Crawler Database Migration.

Revision ID: 9d0e1f2a3b4c
Revises: 8c9d0e1f2a3b
Create Date: 2026-09-14 09:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '9d0e1f2a3b4c'
down_revision = '8c9d0e1f2a3b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. stateful_crawl_sessions
    if 'stateful_crawl_sessions' not in existing_tables:
        op.create_table(
            'stateful_crawl_sessions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('target_origin', sa.String(length=1024), nullable=False),
            sa.Column('identity_id', sa.String(length=64), nullable=False, server_default='anonymous'),
            sa.Column('state_id', sa.String(length=64), nullable=False, server_default='INITIAL'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='INITIALIZED'),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('requests_executed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('requests_blocked', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('requests_failed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('nodes_discovered', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('edges_discovered', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('policy_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 2. stateful_crawl_nodes
    if 'stateful_crawl_nodes' not in existing_tables:
        op.create_table(
            'stateful_crawl_nodes',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('canonical_url', sa.String(length=2048), nullable=False, index=True),
            sa.Column('method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('route_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('identity_id', sa.String(length=64), nullable=False, server_default='anonymous', index=True),
            sa.Column('state_id', sa.String(length=64), nullable=False, server_default='INITIAL', index=True),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='DISCOVERED'),
            sa.Column('epistemic_status', sa.String(length=32), nullable=False, server_default='STATIC_DISCOVERED'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('depth', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('content_type', sa.String(length=128), nullable=False, server_default='text/html'),
            sa.Column('response_status', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('title', sa.String(length=512), nullable=True),
            sa.Column('parameter_keys_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 3. stateful_crawl_edges
    if 'stateful_crawl_edges' not in existing_tables:
        op.create_table(
            'stateful_crawl_edges',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('source_node_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('destination_node_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('edge_type', sa.String(length=32), nullable=False, server_default='HTML_LINK'),
            sa.Column('transition_action', sa.String(length=256), nullable=True),
            sa.Column('evidence_id', sa.String(length=64), nullable=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 4. stateful_crawl_observations
    if 'stateful_crawl_observations' not in existing_tables:
        op.create_table(
            'stateful_crawl_observations',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('node_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('identity_id', sa.String(length=64), nullable=False, server_default='anonymous'),
            sa.Column('state_before', sa.String(length=64), nullable=False),
            sa.Column('state_after', sa.String(length=64), nullable=False),
            sa.Column('url', sa.String(length=2048), nullable=False),
            sa.Column('method', sa.String(length=16), nullable=False),
            sa.Column('response_status', sa.Integer(), nullable=False),
            sa.Column('provenance_source', sa.String(length=32), nullable=False, server_default='DIRECT'),
            sa.Column('crawl_reason', sa.String(length=512), nullable=True),
            sa.Column('priority_reason', sa.String(length=512), nullable=True),
            sa.Column('policy_decision', sa.String(length=64), nullable=False, server_default='ALLOWED'),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )

    # 5. stateful_crawl_snapshots
    if 'stateful_crawl_snapshots' not in existing_tables:
        op.create_table(
            'stateful_crawl_snapshots',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('identity_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('state_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('snapshot_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('cookies_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('auth_tokens_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('session_variables_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 6. stateful_crawl_transitions
    if 'stateful_crawl_transitions' not in existing_tables:
        op.create_table(
            'stateful_crawl_transitions',
            sa.Column('id', sa.String(length=64), primary_key=True),
            sa.Column('session_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('identity_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('from_state', sa.String(length=64), nullable=False),
            sa.Column('to_state', sa.String(length=64), nullable=False),
            sa.Column('action', sa.String(length=256), nullable=False),
            sa.Column('triggering_request_id', sa.String(length=64), nullable=True),
            sa.Column('evidence_hash', sa.String(length=64), nullable=True),
            sa.Column('is_verified', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'stateful_crawl_transitions',
        'stateful_crawl_snapshots',
        'stateful_crawl_observations',
        'stateful_crawl_edges',
        'stateful_crawl_nodes',
        'stateful_crawl_sessions',
    ]

    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

"""Phase 58: Security Knowledge Graph, Campaign Intelligence & Adaptive Orchestration

Revision ID: 3d4e5f6a7b8c
Revises: 2c3d4e5f6a7b
Create Date: 2026-09-13 19:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3d4e5f6a7b8c'
down_revision = '2c3d4e5f6a7b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. knowledge_nodes
    if 'knowledge_nodes' not in existing_tables:
        op.create_table(
            'knowledge_nodes',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('scope_id', sa.String(length=64), nullable=False, server_default='default-scope', index=True),
            sa.Column('node_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('label', sa.String(length=512), nullable=False, index=True),
            sa.Column('canonical_id', sa.String(length=512), nullable=False, index=True),
            sa.Column('fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('criticality', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('is_crown_jewel', sa.Boolean(), nullable=False, server_default=sa.text('false'), index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('state', sa.String(length=32), nullable=False, server_default='ACTIVE', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. knowledge_edges
    if 'knowledge_edges' not in existing_tables:
        op.create_table(
            'knowledge_edges',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('scope_id', sa.String(length=64), nullable=False, server_default='default-scope', index=True),
            sa.Column('source_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('target_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('edge_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('provenance', sa.String(length=128), nullable=False, server_default='DIRECT_OBSERVATION'),
            sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.text('true'), index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. unified_knowledge_snapshots
    if 'unified_knowledge_snapshots' not in existing_tables:
        op.create_table(
            'unified_knowledge_snapshots',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('scope_id', sa.String(length=64), nullable=False, server_default='default-scope', index=True),
            sa.Column('label', sa.String(length=255), nullable=False),
            sa.Column('nodes_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('edges_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('snapshot_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. campaigns
    if 'campaigns' not in existing_tables:
        op.create_table(
            'campaigns',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('scope_id', sa.String(length=64), nullable=False, server_default='default-scope', index=True),
            sa.Column('campaign_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('objective', sa.Text(), nullable=False),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='DRAFT', index=True),
            sa.Column('fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('scope_definition_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 5. campaign_tasks
    if 'campaign_tasks' not in existing_tables:
        op.create_table(
            'campaign_tasks',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('campaign_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('target_endpoint', sa.String(length=2048), nullable=False, index=True),
            sa.Column('http_method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('validation_class', sa.String(length=64), nullable=False, server_default='endpoint_validation', index=True),
            sa.Column('priority_score', sa.Float(), nullable=False, server_default='50.0', index=True),
            sa.Column('priority_rank', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='PENDING', index=True),
            sa.Column('result_outcome', sa.String(length=64), nullable=True),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 6. campaign_budgets
    if 'campaign_budgets' not in existing_tables:
        op.create_table(
            'campaign_budgets',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('campaign_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('max_requests', sa.Integer(), nullable=False, server_default='500'),
            sa.Column('requests_consumed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('max_targets', sa.Integer(), nullable=False, server_default='50'),
            sa.Column('max_concurrent_workers', sa.Integer(), nullable=False, server_default='10'),
            sa.Column('max_duration_seconds', sa.Integer(), nullable=False, server_default='900'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 7. validation_campaign_events
    if 'validation_campaign_events' not in existing_tables:
        op.create_table(
            'validation_campaign_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('campaign_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('event_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 8. risk_signals
    if 'risk_signals' not in existing_tables:
        op.create_table(
            'risk_signals',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('indicator_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('severity', sa.String(length=20), nullable=False, server_default='MEDIUM', index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.8'),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('factors_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 9. risk_forecasts
    if 'risk_forecasts' not in existing_tables:
        op.create_table(
            'risk_forecasts',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('current_risk', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('projected_7d_risk', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('projected_30d_risk', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('current_cpi', sa.Float(), nullable=False, server_default='100.0'),
            sa.Column('projected_7d_cpi', sa.Float(), nullable=False, server_default='100.0'),
            sa.Column('projected_30d_cpi', sa.Float(), nullable=False, server_default='100.0'),
            sa.Column('trend', sa.String(length=32), nullable=False, server_default='STABLE', index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.8'),
            sa.Column('contributors_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('recommended_actions_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 10. blast_radius_assessments
    if 'blast_radius_assessments' not in existing_tables:
        op.create_table(
            'blast_radius_assessments',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('origin_node_id', sa.String(length=255), nullable=False, index=True),
            sa.Column('blast_radius_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('severity', sa.String(length=20), nullable=False, server_default='LOW', index=True),
            sa.Column('affected_components_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('critical_components_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('reasoning_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 11. analyst_tasks
    if 'analyst_tasks' not in existing_tables:
        op.create_table(
            'analyst_tasks',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('category', sa.String(length=64), nullable=False, index=True),
            sa.Column('title', sa.String(length=512), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('asset_identifier', sa.String(length=2048), nullable=False, index=True),
            sa.Column('finding_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('campaign_id', sa.String(length=64), nullable=True, index=True),
            sa.Column('risk_score', sa.Float(), nullable=False, server_default='5.0', index=True),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='OPEN', index=True),
            sa.Column('recommended_action', sa.Text(), nullable=False, server_default=''),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 12. analyst_feedback
    if 'analyst_feedback' not in existing_tables:
        op.create_table(
            'analyst_feedback',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('task_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('analyst_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('action', sa.String(length=64), nullable=False, index=True),
            sa.Column('notes', sa.Text(), nullable=False, server_default=''),
            sa.Column('previous_state', sa.String(length=32), nullable=False),
            sa.Column('new_state', sa.String(length=32), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table('analyst_feedback')
    op.drop_table('analyst_tasks')
    op.drop_table('blast_radius_assessments')
    op.drop_table('risk_forecasts')
    op.drop_table('risk_signals')
    op.drop_table('validation_campaign_events')
    op.drop_table('campaign_budgets')
    op.drop_table('campaign_tasks')
    op.drop_table('campaigns')
    op.drop_table('unified_knowledge_snapshots')
    op.drop_table('knowledge_edges')
    op.drop_table('knowledge_nodes')

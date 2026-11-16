"""Phase 56: Attack-Path Intelligence, Risk Prioritization, Stateful Workflows & Finding Decisions

Revision ID: 1b2c3d4e5f6a
Revises: 0a1b2c3d4e5f
Create Date: 2026-09-13 16:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1b2c3d4e5f6a'
down_revision = '0a1b2c3d4e5f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. security_asset_nodes
    if 'security_asset_nodes' not in existing_tables:
        op.create_table(
            'security_asset_nodes',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('node_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('entity_id', sa.String(length=255), nullable=False, index=True),
            sa.Column('label', sa.String(length=255), nullable=False),
            sa.Column('exposure', sa.String(length=50), nullable=False, server_default='INTERNAL', index=True),
            sa.Column('criticality', sa.String(length=50), nullable=False, server_default='MEDIUM', index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_asset_edges
    if 'security_asset_edges' not in existing_tables:
        op.create_table(
            'security_asset_edges',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('source_node_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('target_node_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('edge_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('confidence', sa.String(length=20), nullable=False, server_default='MEDIUM'),
            sa.Column('provenance_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. risk_assessments
    if 'risk_assessments' not in existing_tables:
        op.create_table(
            'risk_assessments',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('entity_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('entity_id', sa.String(length=255), nullable=False, index=True),
            sa.Column('risk_score', sa.Float(), nullable=False, server_default='0.0', index=True),
            sa.Column('priority', sa.String(length=20), nullable=False, server_default='MEDIUM', index=True),
            sa.Column('impact_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('exposure_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('exploitability_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('criticality_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('path_relevance_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('justifications_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. workflow_states
    if 'workflow_states' not in existing_tables:
        op.create_table(
            'workflow_states',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('workflow_name', sa.String(length=128), nullable=False, index=True),
            sa.Column('state_name', sa.String(length=64), nullable=False, index=True),
            sa.Column('is_initial', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('is_terminal', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('preconditions_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 5. workflow_transitions
    if 'workflow_transitions' not in existing_tables:
        op.create_table(
            'workflow_transitions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('workflow_name', sa.String(length=128), nullable=False, index=True),
            sa.Column('from_state', sa.String(length=64), nullable=False, index=True),
            sa.Column('to_state', sa.String(length=64), nullable=False, index=True),
            sa.Column('action_endpoint', sa.String(length=2048), nullable=True),
            sa.Column('http_method', sa.String(length=10), nullable=False, server_default='POST'),
            sa.Column('is_allowed', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 6. identity_relationships
    if 'identity_relationships' not in existing_tables:
        op.create_table(
            'identity_relationships',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('identity_name', sa.String(length=128), nullable=False, index=True),
            sa.Column('role_name', sa.String(length=64), nullable=False, index=True),
            sa.Column('permission', sa.String(length=128), nullable=False, index=True),
            sa.Column('resource_id', sa.String(length=255), nullable=True, index=True),
            sa.Column('endpoint', sa.String(length=2048), nullable=True),
            sa.Column('http_method', sa.String(length=10), nullable=False, server_default='GET'),
            sa.Column('is_expected', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 7. evidence_assessments
    if 'evidence_assessments' not in existing_tables:
        op.create_table(
            'evidence_assessments',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('finding_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('completeness_score', sa.Float(), nullable=False, server_default='0.0', index=True),
            sa.Column('dimensions_evaluated', sa.Integer(), nullable=False, server_default='10'),
            sa.Column('dimensions_satisfied', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('dimension_breakdown_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('missing_elements_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 8. evidence_contradictions
    if 'evidence_contradictions' not in existing_tables:
        op.create_table(
            'evidence_contradictions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('finding_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('contradiction_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('severity', sa.String(length=20), nullable=False, server_default='MEDIUM', index=True),
            sa.Column('observation_a_id', sa.String(length=64), nullable=False),
            sa.Column('observation_b_id', sa.String(length=64), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('downgrade_applied', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('resolution_notes', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 9. finding_decisions
    if 'finding_decisions' not in existing_tables:
        op.create_table(
            'finding_decisions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('finding_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('machine_recommendation', sa.String(length=32), nullable=False, index=True),
            sa.Column('analyst_decision', sa.String(length=32), nullable=True, index=True),
            sa.Column('analyst_user_id', sa.String(length=64), nullable=True),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='PENDING_REVIEW', index=True),
            sa.Column('decision_notes', sa.Text(), nullable=True),
            sa.Column('reasons_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('audit_trail_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    tables = [
        'finding_decisions',
        'evidence_contradictions',
        'evidence_assessments',
        'identity_relationships',
        'workflow_transitions',
        'workflow_states',
        'risk_assessments',
        'security_asset_edges',
        'security_asset_nodes',
    ]
    for table in tables:
        op.drop_table(table)

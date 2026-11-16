"""Phase 54: Advanced Vulnerability Coverage, Evidence Correlation, Finding Triage & Production Reliability

Revision ID: f9a0b1c2d3e4
Revises: e8f9a0b1c2d3
Create Date: 2026-09-13 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f9a0b1c2d3e4'
down_revision = 'e8f9a0b1c2d3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. canonical_vulnerabilities
    if 'canonical_vulnerabilities' not in existing_tables:
        op.create_table(
            'canonical_vulnerabilities',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('canonical_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('title', sa.String(length=255), nullable=False),
            sa.Column('vulnerability_class', sa.String(length=64), nullable=False, index=True),
            sa.Column('asset', sa.String(length=255), nullable=False),
            sa.Column('endpoint', sa.String(length=2048), nullable=False),
            sa.Column('parameter', sa.String(length=255), nullable=True),
            sa.Column('location', sa.String(length=50), nullable=False, server_default='QUERY'),
            sa.Column('severity', sa.String(length=20), nullable=False, server_default='MEDIUM'),
            sa.Column('confidence', sa.String(length=20), nullable=False, server_default='MEDIUM'),
            sa.Column('status', sa.String(length=30), nullable=False, server_default='NEW', index=True),
            sa.Column('primary_finding_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('suppression_reason', sa.String(length=255), nullable=True),
            sa.Column('observations_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('verification_attempts_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. evidence_nodes
    if 'evidence_nodes' not in existing_tables:
        op.create_table(
            'evidence_nodes',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('node_type', sa.String(length=32), nullable=False, index=True),
            sa.Column('identifier', sa.String(length=255), nullable=False, index=True),
            sa.Column('label', sa.String(length=255), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. evidence_edges
    if 'evidence_edges' not in existing_tables:
        op.create_table(
            'evidence_edges',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('source_node_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('target_node_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('edge_type', sa.String(length=32), nullable=False, index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. triage_audit_records
    if 'triage_audit_records' not in existing_tables:
        op.create_table(
            'triage_audit_records',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('canonical_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('finding_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('action', sa.String(length=32), nullable=False, index=True),
            sa.Column('reason', sa.String(length=255), nullable=False),
            sa.Column('actor', sa.String(length=64), nullable=False, server_default='HORIZON_CORRELATION_ENGINE'),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if 'triage_audit_records' in existing_tables:
        op.drop_table('triage_audit_records')
    if 'evidence_edges' in existing_tables:
        op.drop_table('evidence_edges')
    if 'evidence_nodes' in existing_tables:
        op.drop_table('evidence_nodes')
    if 'canonical_vulnerabilities' in existing_tables:
        op.drop_table('canonical_vulnerabilities')

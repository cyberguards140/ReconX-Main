"""Phase 60: Autonomous Security Verification, Exploitability Reasoning & Evidence Correlation

Revision ID: 5f6a7b8c9d0e
Revises: 4e5f6a7b8c9d
Create Date: 2026-09-13 22:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '5f6a7b8c9d0e'
down_revision = '4e5f6a7b8c9d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. verification_hypotheses
    if 'verification_hypotheses' not in existing_tables:
        op.create_table(
            'verification_hypotheses',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('hypothesis_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('candidate_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('target', sa.String(length=512), nullable=False, index=True),
            sa.Column('endpoint', sa.String(length=512), nullable=False, index=True),
            sa.Column('method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('parameter', sa.String(length=256), nullable=True),
            sa.Column('vulnerability_class', sa.String(length=64), nullable=False, index=True),
            sa.Column('safety_classification', sa.String(length=32), nullable=False, server_default='BENIGN_PROBE'),
            sa.Column('security_hypothesis', sa.Text(), nullable=False),
            sa.Column('preconditions_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('expected_behavior', sa.Text(), nullable=False, server_default=''),
            sa.Column('observed_anomaly', sa.Text(), nullable=False, server_default=''),
            sa.Column('required_evidence_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('verification_strategy', sa.Text(), nullable=False, server_default=''),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. finding_evidence_nodes
    if 'finding_evidence_nodes' not in existing_tables:
        op.create_table(
            'finding_evidence_nodes',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('finding_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('node_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('node_type', sa.String(length=32), nullable=False, index=True),
            sa.Column('payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('sha256_digest', sa.String(length=64), nullable=False, index=True),
            sa.Column('parent_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. verified_findings
    if 'verified_findings' not in existing_tables:
        op.create_table(
            'verified_findings',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('finding_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('target', sa.String(length=512), nullable=False, index=True),
            sa.Column('endpoint', sa.String(length=512), nullable=False, index=True),
            sa.Column('vulnerability_class', sa.String(length=64), nullable=False, index=True),
            sa.Column('title', sa.String(length=512), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('lifecycle_state', sa.String(length=32), nullable=False, server_default='VERIFIED', index=True),
            sa.Column('hypothesis_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('evidence_root_id', sa.String(length=64), nullable=False),
            sa.Column('exploitability_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('poc_json', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. rejection_audits
    if 'rejection_audits' not in existing_tables:
        op.create_table(
            'rejection_audits',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('rejection_id', sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column('candidate_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('target', sa.String(length=512), nullable=False, index=True),
            sa.Column('endpoint', sa.String(length=512), nullable=False, index=True),
            sa.Column('reason', sa.String(length=64), nullable=False, index=True),
            sa.Column('rationale', sa.Text(), nullable=False),
            sa.Column('evidence_hash', sa.String(length=64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if 'rejection_audits' in existing_tables:
        op.drop_table('rejection_audits')

    if 'verified_findings' in existing_tables:
        op.drop_table('verified_findings')

    if 'finding_evidence_nodes' in existing_tables:
        op.drop_table('finding_evidence_nodes')

    if 'verification_hypotheses' in existing_tables:
        op.drop_table('verification_hypotheses')

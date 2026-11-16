"""Phase 86: Security Validation Evidence Fabric & Cryptographic Evidence Lineage (HEF & HELE).

Revision ID: c2d3e4f5a0b1
Revises: b1c2d3e4f5a0
Create Date: 2026-09-16 18:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c2d3e4f5a0b1'
down_revision = 'b1c2d3e4f5a0'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. evidence_records
    if 'evidence_records' not in existing_tables:
        op.create_table(
            'evidence_records',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('type', sa.String(64), nullable=False, index=True),
            sa.Column('source', sa.String(128), nullable=False, index=True),
            sa.Column('content_hash', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=True, index=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('environment_id', sa.String(64), nullable=True, index=True),
            sa.Column('raw_payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('normalized_payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('provenance_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('freshness_state', sa.String(32), nullable=False, index=True, server_default='FRESH'),
            sa.Column('lifecycle_state', sa.String(32), nullable=False, index=True, server_default='ACTIVE'),
            sa.Column('storage_tier', sa.String(32), nullable=False, server_default='HOT'),
            sa.Column('epistemic_class', sa.String(32), nullable=False, server_default='OBSERVED'),
            sa.Column('redaction_type', sa.String(32), nullable=False, server_default='NONE'),
            sa.Column('is_redacted', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('quality_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 2. evidence_versions
    if 'evidence_versions' not in existing_tables:
        op.create_table(
            'evidence_versions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('evidence_id', sa.String(64), sa.ForeignKey('evidence_records.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('version_number', sa.Integer(), nullable=False),
            sa.Column('content_hash', sa.String(64), nullable=False),
            sa.Column('normalized_payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_by', sa.String(128), nullable=False, server_default='system'),
        )

    # 3. evidence_relationships
    if 'evidence_relationships' not in existing_tables:
        op.create_table(
            'evidence_relationships',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('source_id', sa.String(64), nullable=False, index=True),
            sa.Column('source_type', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_type', sa.String(64), nullable=False),
            sa.Column('relationship_type', sa.String(64), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. evidence_bundles
    if 'evidence_bundles' not in existing_tables:
        op.create_table(
            'evidence_bundles',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('target_id', sa.String(64), nullable=True, index=True),
            sa.Column('environment_id', sa.String(64), nullable=True, index=True),
            sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('bundle_hash', sa.String(64), nullable=False, index=True),
            sa.Column('reproducibility_hash', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. evidence_manifests
    if 'evidence_manifests' not in existing_tables:
        op.create_table(
            'evidence_manifests',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('bundle_id', sa.String(64), sa.ForeignKey('evidence_bundles.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('merkle_root_hash', sa.String(64), nullable=False, index=True),
            sa.Column('manifest_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. evidence_conflicts
    if 'evidence_conflicts' not in existing_tables:
        op.create_table(
            'evidence_conflicts',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('supporting_evidence_id', sa.String(64), nullable=False, index=True),
            sa.Column('contradicting_evidence_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=True, index=True),
            sa.Column('entity_type', sa.String(64), nullable=False, index=True),
            sa.Column('entity_id', sa.String(64), nullable=False, index=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='OPEN', index=True),
            sa.Column('resolution_notes', sa.Text(), nullable=True),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. evidence_tombstones
    if 'evidence_tombstones' not in existing_tables:
        op.create_table(
            'evidence_tombstones',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('evidence_id', sa.String(64), nullable=False, index=True),
            sa.Column('content_hash', sa.String(64), nullable=False, index=True),
            sa.Column('reason', sa.String(256), nullable=False),
            sa.Column('policy_reference', sa.String(128), nullable=False),
            sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'evidence_tombstones',
        'evidence_conflicts',
        'evidence_manifests',
        'evidence_bundles',
        'evidence_relationships',
        'evidence_versions',
        'evidence_records',
    ]
    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

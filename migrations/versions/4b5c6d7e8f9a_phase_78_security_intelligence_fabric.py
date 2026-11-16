"""Phase 78: Security Knowledge Graph, Cross-Scan Learning & Attack-Surface Intelligence Fabric (HSIF).

Revision ID: 4b5c6d7e8f9a
Revises: 3a4b5c6d7e8f
Create Date: 2026-09-14 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '4b5c6d7e8f9a'
down_revision = '3a4b5c6d7e8f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Determine JSON type based on dialect
    is_postgres = bind.dialect.name == 'postgresql'
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_postgres else sa.JSON()

    # 1. hsif_knowledge_entities
    if 'hsif_knowledge_entities' not in existing_tables:
        op.create_table(
            'hsif_knowledge_entities',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('entity_type', sa.String(48), nullable=False, index=True),
            sa.Column('name', sa.String(255), nullable=False),
            sa.Column('fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('lifecycle_status', sa.String(32), nullable=False, server_default='NEW'),
            sa.Column('criticality', sa.String(24), nullable=False, server_default='UNKNOWN'),
            sa.Column('sensitivity', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('observed_versions', json_type, nullable=False),
            sa.Column('metadata_json', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. hsif_knowledge_relationships
    if 'hsif_knowledge_relationships' not in existing_tables:
        op.create_table(
            'hsif_knowledge_relationships',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('source_entity_id', sa.String(64), sa.ForeignKey('hsif_knowledge_entities.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('target_entity_id', sa.String(64), sa.ForeignKey('hsif_knowledge_entities.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('relationship_type', sa.String(48), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('properties_json', json_type, nullable=False),
        )

    # 3. hsif_entity_versions
    if 'hsif_entity_versions' not in existing_tables:
        op.create_table(
            'hsif_entity_versions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('entity_id', sa.String(64), sa.ForeignKey('hsif_knowledge_entities.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('version_number', sa.Integer(), nullable=False),
            sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('fingerprint', sa.String(64), nullable=False),
            sa.Column('state_diff_json', json_type, nullable=False),
        )

    # 4. hsif_knowledge_facts
    if 'hsif_knowledge_facts' not in existing_tables:
        op.create_table(
            'hsif_knowledge_facts',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('subject_entity_id', sa.String(64), sa.ForeignKey('hsif_knowledge_entities.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('property_name', sa.String(64), nullable=False, index=True),
            sa.Column('property_value_json', json_type, nullable=False),
            sa.Column('is_unknown', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('source_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('last_verified', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. hsif_knowledge_sources
    if 'hsif_knowledge_sources' not in existing_tables:
        op.create_table(
            'hsif_knowledge_sources',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('fact_id', sa.String(64), sa.ForeignKey('hsif_knowledge_facts.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('source_module', sa.String(64), nullable=False),
            sa.Column('claim_type', sa.String(32), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('evidence_ref', sa.String(64), nullable=False),
            sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. hsif_security_controls
    if 'hsif_security_controls' not in existing_tables:
        op.create_table(
            'hsif_security_controls',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_entity_id', sa.String(64), sa.ForeignKey('hsif_knowledge_entities.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('control_type', sa.String(48), nullable=False, index=True),
            sa.Column('effectiveness', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('observed_behavior', sa.String(64), nullable=False, server_default='UNKNOWN'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('last_verified', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('evidence_ids_json', json_type, nullable=False),
        )

    # 7. hsif_knowledge_snapshots
    if 'hsif_knowledge_snapshots' not in existing_tables:
        op.create_table(
            'hsif_knowledge_snapshots',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('target', sa.Text(), nullable=False, index=True),
            sa.Column('snapshot_name', sa.String(128), nullable=False),
            sa.Column('entity_count', sa.Integer(), nullable=False),
            sa.Column('relationship_count', sa.Integer(), nullable=False),
            sa.Column('findings_count', sa.Integer(), nullable=False),
            sa.Column('snapshot_hash', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. hsif_snapshot_diffs
    if 'hsif_snapshot_diffs' not in existing_tables:
        op.create_table(
            'hsif_snapshot_diffs',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('snapshot_a_id', sa.String(64), sa.ForeignKey('hsif_knowledge_snapshots.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('snapshot_b_id', sa.String(64), sa.ForeignKey('hsif_knowledge_snapshots.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('added_entities_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('removed_entities_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('changed_entities_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('security_relevant_changes_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('diff_payload_json', json_type, nullable=False),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. hsif_finding_history
    if 'hsif_finding_history' not in existing_tables:
        op.create_table(
            'hsif_finding_history',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('finding_id', sa.String(64), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('status', sa.String(32), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('trigger_event', sa.String(64), nullable=False),
            sa.Column('evidence_ids_json', json_type, nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 10. hsif_evidence_lineage
    if 'hsif_evidence_lineage' not in existing_tables:
        op.create_table(
            'hsif_evidence_lineage',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('fact_id', sa.String(64), sa.ForeignKey('hsif_knowledge_facts.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('evidence_id', sa.String(64), nullable=False, index=True),
            sa.Column('request_id', sa.String(64), nullable=False),
            sa.Column('response_id', sa.String(64), nullable=False),
            sa.Column('investigation_id', sa.String(64), nullable=False, index=True),
            sa.Column('run_id', sa.String(64), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 11. hsif_entity_annotations
    if 'hsif_entity_annotations' not in existing_tables:
        op.create_table(
            'hsif_entity_annotations',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('entity_id', sa.String(64), sa.ForeignKey('hsif_knowledge_entities.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('analyst_id', sa.String(64), nullable=False, index=True),
            sa.Column('annotation_type', sa.String(32), nullable=False),
            sa.Column('content', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 12. hsif_knowledge_corrections
    if 'hsif_knowledge_corrections' not in existing_tables:
        op.create_table(
            'hsif_knowledge_corrections',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('fact_id', sa.String(64), sa.ForeignKey('hsif_knowledge_facts.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('analyst_id', sa.String(64), nullable=False, index=True),
            sa.Column('action', sa.String(32), nullable=False),
            sa.Column('previous_value_json', json_type, nullable=False),
            sa.Column('corrected_value_json', json_type, nullable=False),
            sa.Column('rationale', sa.Text(), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    # Drop in reverse dependency order
    op.drop_table('hsif_knowledge_corrections')
    op.drop_table('hsif_entity_annotations')
    op.drop_table('hsif_evidence_lineage')
    op.drop_table('hsif_finding_history')
    op.drop_table('hsif_snapshot_diffs')
    op.drop_table('hsif_knowledge_snapshots')
    op.drop_table('hsif_security_controls')
    op.drop_table('hsif_knowledge_sources')
    op.drop_table('hsif_knowledge_facts')
    op.drop_table('hsif_entity_versions')
    op.drop_table('hsif_knowledge_relationships')
    op.drop_table('hsif_knowledge_entities')

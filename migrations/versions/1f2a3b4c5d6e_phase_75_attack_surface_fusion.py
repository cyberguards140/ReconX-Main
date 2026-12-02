"""Phase 75: Unified Attack-Surface Fusion & Security Knowledge Graph Database Migration.

Revision ID: 1f2a3b4c5d6e
Revises: 0e1f2a3b4c5d
Create Date: 2026-09-14 10:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1f2a3b4c5d6e'
down_revision = '0e1f2a3b4c5d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. attack_surface_nodes
    if 'attack_surface_nodes' not in existing_tables:
        op.create_table(
            'attack_surface_nodes',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('canonical_id', sa.String(length=512), nullable=False, index=True),
            sa.Column('entity_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('canonical_value', sa.String(length=2048), nullable=False),
            sa.Column('scope', sa.String(length=64), nullable=False, server_default='IN_SCOPE', index=True),
            sa.Column('confidence_level', sa.String(length=32), nullable=False, server_default='LOW', index=True),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. attack_surface_edges
    if 'attack_surface_edges' not in existing_tables:
        op.create_table(
            'attack_surface_edges',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('source_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('target_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('relationship_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('source_system', sa.String(length=64), nullable=False, server_default='FUSION'),
            sa.Column('identity_context', sa.String(length=64), nullable=False, server_default='anonymous', index=True),
            sa.Column('state_context', sa.String(length=64), nullable=False, server_default='anonymous', index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. attack_surface_snapshots
    if 'attack_surface_snapshots' not in existing_tables:
        op.create_table(
            'attack_surface_snapshots',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('label', sa.String(length=255), nullable=False),
            sa.Column('nodes_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('edges_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('snapshot_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 4. attack_surface_evidence_links
    if 'attack_surface_evidence_links' not in existing_tables:
        op.create_table(
            'attack_surface_evidence_links',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('node_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('edge_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('evidence_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('source_system', sa.String(length=64), nullable=False),
            sa.Column('strength', sa.String(length=32), nullable=False, server_default='OBSERVED'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 5. attack_surface_candidates
    if 'attack_surface_candidates' not in existing_tables:
        op.create_table(
            'attack_surface_candidates',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('candidate_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('title', sa.String(length=512), nullable=False),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='CANDIDATE', index=True),
            sa.Column('severity', sa.String(length=32), nullable=False, server_default='INFO'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('correlation_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    for table in [
        'attack_surface_candidates',
        'attack_surface_evidence_links',
        'attack_surface_snapshots',
        'attack_surface_edges',
        'attack_surface_nodes',
    ]:
        if table in existing_tables:
            op.drop_table(table)

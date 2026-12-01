"""Stage 22 Topology Intelligence tables

Revision ID: p400_13
Revises: p400_12
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_13"
down_revision: Union[str, Sequence[str], None] = "p400_12"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "topology_relationships" not in existing:
        op.create_table(
            "topology_relationships",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False, server_default='default'),
            sa.Column("source_id", sa.String(length=255), nullable=False),
            sa.Column("target_id", sa.String(length=255), nullable=False),
            sa.Column("relationship_type", sa.String(length=64), nullable=False),
            sa.Column("directionality", sa.String(length=32), nullable=False, server_default='DIRECTED'),
            sa.Column("evidence_type", sa.String(length=32), nullable=False, server_default='DIRECTLY_OBSERVED'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("confidence_level", sa.String(length=32), nullable=False, server_default='CONFIRMED'),
            sa.Column("source_tool", sa.String(length=64), nullable=False, server_default='reconx_extraction_engine'),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("observation_timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_topology_rel_project", "topology_relationships", ['project_id'], unique=False)
        op.create_index("ix_topology_rel_source", "topology_relationships", ['source_id'], unique=False)
        op.create_index("ix_topology_rel_target", "topology_relationships", ['target_id'], unique=False)
        op.create_index("ix_topology_rel_type", "topology_relationships", ['relationship_type'], unique=False)
    if "infrastructure_dependencies" not in existing:
        op.create_table(
            "infrastructure_dependencies",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False, server_default='default'),
            sa.Column("source_asset", sa.String(length=255), nullable=False),
            sa.Column("provider_asset", sa.String(length=255), nullable=False),
            sa.Column("dependency_type", sa.String(length=64), nullable=False),
            sa.Column("is_critical", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("evidence", sa.Text(), nullable=False, server_default=''),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_infra_dep_project", "infrastructure_dependencies", ['project_id'], unique=False)
        op.create_index("ix_infra_dep_source", "infrastructure_dependencies", ['source_asset'], unique=False)
        op.create_index("ix_infra_dep_provider", "infrastructure_dependencies", ['provider_asset'], unique=False)
        op.create_index("ix_infra_dep_type", "infrastructure_dependencies", ['dependency_type'], unique=False)
    if "graph_snapshots" not in existing:
        op.create_table(
            "graph_snapshots",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=True),
            sa.Column("environment_id", sa.String(length=64), nullable=True),
            sa.Column("state_version", sa.Integer(), nullable=False, server_default='1'),
            sa.Column("evidence_state_hash", sa.String(length=64), nullable=False, server_default=''),
            sa.Column("schema_version", sa.String(length=32), nullable=False, server_default='3.0.0'),
            sa.Column("calculation_version", sa.String(length=32), nullable=False, server_default='phase87-v1'),
            sa.Column("node_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("edge_count", sa.Integer(), nullable=False, server_default='0'),
            sa.Column("snapshot_hash", sa.String(length=64), nullable=False),
            sa.Column("nodes_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("edges_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_graph_snapshots_environment_id", "graph_snapshots", ['environment_id'], unique=False)
        op.create_index("ix_graph_snapshots_snapshot_hash", "graph_snapshots", ['snapshot_hash'], unique=False)
        op.create_index("ix_graph_snapshots_created_at", "graph_snapshots", ['created_at'], unique=False)
        op.create_index("ix_graph_snapshots_project_id", "graph_snapshots", ['project_id'], unique=False)
    if "graph_changes" not in existing:
        op.create_table(
            "graph_changes",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("snapshot_id", sa.String(length=64), nullable=False),
            sa.Column("previous_snapshot_id", sa.String(length=64), nullable=True),
            sa.Column("entity_type", sa.String(length=64), nullable=False),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("diff_type", sa.String(length=32), nullable=False),
            sa.Column("old_value_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("new_value_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("evidence_ids_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("epistemic_class", sa.String(length=32), nullable=False, server_default='OBSERVED'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_graph_changes_entity_id", "graph_changes", ['entity_id'], unique=False)
        op.create_index("ix_graph_changes_snapshot_id", "graph_changes", ['snapshot_id'], unique=False)
        op.create_index("ix_graph_changes_diff_type", "graph_changes", ['diff_type'], unique=False)
        op.create_index("ix_graph_changes_entity_type", "graph_changes", ['entity_type'], unique=False)
        op.create_index("ix_graph_changes_created_at", "graph_changes", ['created_at'], unique=False)
        op.create_index("ix_graph_changes_previous_snapshot_id", "graph_changes", ['previous_snapshot_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "graph_changes" in existing:
        op.drop_table("graph_changes")
    if "graph_snapshots" in existing:
        op.drop_table("graph_snapshots")
    if "infrastructure_dependencies" in existing:
        op.drop_table("infrastructure_dependencies")
    if "topology_relationships" in existing:
        op.drop_table("topology_relationships")

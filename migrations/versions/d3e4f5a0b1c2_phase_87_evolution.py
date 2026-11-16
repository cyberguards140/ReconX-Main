"""Phase 87: Security Knowledge Graph Intelligence & Evolution.

Revision ID: d3e4f5a0b1c2
Revises: c2d3e4f5a0b1
Create Date: 2026-09-16 18:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd3e4f5a0b1c2'
down_revision = 'c2d3e4f5a0b1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. graph_snapshots
    if 'graph_snapshots' not in existing_tables:
        op.create_table(
            'graph_snapshots',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('environment_id', sa.String(64), nullable=True, index=True),
            sa.Column('state_version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('evidence_state_hash', sa.String(64), nullable=False, server_default=''),
            sa.Column('schema_version', sa.String(32), nullable=False, server_default='3.0.0'),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='phase87-v1'),
            sa.Column('node_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('edge_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('snapshot_hash', sa.String(64), nullable=False, index=True),
            sa.Column('nodes_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('edges_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 2. graph_changes
    if 'graph_changes' not in existing_tables:
        op.create_table(
            'graph_changes',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('snapshot_id', sa.String(64), sa.ForeignKey('graph_snapshots.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('previous_snapshot_id', sa.String(64), nullable=True, index=True),
            sa.Column('entity_type', sa.String(64), nullable=False, index=True),
            sa.Column('entity_id', sa.String(64), nullable=False, index=True),
            sa.Column('diff_type', sa.String(32), nullable=False, index=True),
            sa.Column('old_value_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('new_value_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('epistemic_class', sa.String(32), nullable=False, server_default='OBSERVED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 3. change_relationships
    if 'change_relationships' not in existing_tables:
        op.create_table(
            'change_relationships',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('source_change_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_change_id', sa.String(64), nullable=False, index=True),
            sa.Column('relation_type', sa.String(64), nullable=False, index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. change_clusters
    if 'change_clusters' not in existing_tables:
        op.create_table(
            'change_clusters',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('window_type', sa.String(32), nullable=False, server_default='DEPLOYMENT'),
            sa.Column('change_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('cluster_size', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blast_radius_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('fingerprint_hash', sa.String(64), nullable=False, server_default='', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 5. change_fingerprints
    if 'change_fingerprints' not in existing_tables:
        op.create_table(
            'change_fingerprints',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('fingerprint_hash', sa.String(64), nullable=False, unique=True, index=True),
            sa.Column('pattern_type', sa.String(64), nullable=False, index=True),
            sa.Column('components_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('historical_occurrences', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. evolution_signals
    if 'evolution_signals' not in existing_tables:
        op.create_table(
            'evolution_signals',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('type', sa.String(64), nullable=False, index=True),
            sa.Column('state', sa.String(32), nullable=False, server_default='NEW', index=True),
            sa.Column('epistemic_class', sa.String(32), nullable=False, server_default='PROJECTED'),
            sa.Column('entities_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('severity_context', sa.String(32), nullable=False, server_default='MEDIUM'),
            sa.Column('trigger_changes_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('unknowns_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('recommended_validation_type', sa.String(64), nullable=True),
            sa.Column('suppression_reason', sa.String(256), nullable=True),
            sa.Column('suppressed_by', sa.String(128), nullable=True),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 7. evolution_patterns
    if 'evolution_patterns' not in existing_tables:
        op.create_table(
            'evolution_patterns',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('type', sa.String(64), nullable=False, index=True),
            sa.Column('pattern_confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('supporting_events_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('minimum_observations', sa.Integer(), nullable=False, server_default='2'),
            sa.Column('description', sa.String(256), nullable=False, server_default=''),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 8. evolution_baselines
    if 'evolution_baselines' not in existing_tables:
        op.create_table(
            'evolution_baselines',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('environment_id', sa.String(64), nullable=True, index=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('snapshot_id', sa.String(64), nullable=False, index=True),
            sa.Column('authorized_by', sa.String(128), nullable=False),
            sa.Column('audit_reason', sa.String(256), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. risk_trajectories
    if 'risk_trajectories' not in existing_tables:
        op.create_table(
            'risk_trajectories',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('trajectory_type', sa.String(32), nullable=False, index=True),
            sa.Column('velocity', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('acceleration', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('data_points_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 10. surface_metrics
    if 'surface_metrics' not in existing_tables:
        op.create_table(
            'surface_metrics',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('churn_level', sa.String(32), nullable=False, index=True),
            sa.Column('growth_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('reduction_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('modified_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('reappeared_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('asset_stability', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('service_stability', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('endpoint_stability', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('control_stability', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('overall_stability', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('changes_per_day', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('window_hours', sa.Integer(), nullable=False, server_default='24'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 11. validation_recommendations
    if 'validation_recommendations' not in existing_tables:
        op.create_table(
            'validation_recommendations',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('signal_id', sa.String(64), nullable=True, index=True),
            sa.Column('target_id', sa.String(64), nullable=True, index=True),
            sa.Column('endpoint_id', sa.String(64), nullable=True, index=True),
            sa.Column('control_id', sa.String(64), nullable=True, index=True),
            sa.Column('validation_type', sa.String(64), nullable=False),
            sa.Column('estimated_uncertainty_reduction', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('estimated_cost', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('budget_passed', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('priority_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('reasoning', sa.String(512), nullable=False, server_default=''),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'validation_recommendations',
        'surface_metrics',
        'risk_trajectories',
        'evolution_baselines',
        'evolution_patterns',
        'evolution_signals',
        'change_fingerprints',
        'change_clusters',
        'change_relationships',
        'graph_changes',
        'graph_snapshots',
    ]
    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

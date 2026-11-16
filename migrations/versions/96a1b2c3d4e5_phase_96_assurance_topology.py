"""Phase 96: Assurance Dependency Topology, Critical Control Mapping & Adaptive Validation Coverage Engine.

Revision ID: 96a1b2c3d4e5
Revises: 95a1b2c3d4e5
Create Date: 2026-09-18 20:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '96a1b2c3d4e5'
down_revision = '95a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_topology_snapshots
    if 'assurance_topology_snapshots' not in existing_tables:
        op.create_table(
            'assurance_topology_snapshots',
            sa.Column('topology_snapshot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=False),
            sa.Column('control_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('objective_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('assurance_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unknown_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('contradictory_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('stale_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('critical_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('single_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('redundant_dependency_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('coverage_summary', sa.JSON(), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='96.1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_topology_snapshots_proj_env', 'assurance_topology_snapshots', ['project_id', 'environment_id'])
        op.create_index('ix_topology_snapshots_ksnap', 'assurance_topology_snapshots', ['knowledge_snapshot_id'])

    # 2. assurance_dependencies
    if 'assurance_dependencies' not in existing_tables:
        op.create_table(
            'assurance_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('source_entity_type', sa.String(32), nullable=False),
            sa.Column('source_entity_id', sa.String(128), nullable=False),
            sa.Column('destination_entity_type', sa.String(32), nullable=False),
            sa.Column('destination_entity_id', sa.String(128), nullable=False),
            sa.Column('relationship_type', sa.String(64), nullable=False),
            sa.Column('relationship_state', sa.String(32), nullable=False, server_default='OBSERVED'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('source', sa.String(64), nullable=False, server_default='TOPOLOGY_ENGINE'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='96.1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_deps_src_dest', 'assurance_dependencies', ['source_entity_id', 'destination_entity_id'])
        op.create_index('ix_assurance_deps_proj_rel', 'assurance_dependencies', ['project_id', 'relationship_type'])
        op.create_index('ix_assurance_deps_state', 'assurance_dependencies', ['relationship_state'])

    # 3. assurance_dependency_history
    if 'assurance_dependency_history' not in existing_tables:
        op.create_table(
            'assurance_dependency_history',
            sa.Column('history_id', sa.String(64), primary_key=True),
            sa.Column('dependency_id', sa.String(64), nullable=False),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('change_reason', sa.Text(), nullable=False),
            sa.Column('transition_time', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_dependency_history_dep', 'assurance_dependency_history', ['dependency_id'])

    # 4. assurance_dependency_candidates
    if 'assurance_dependency_candidates' not in existing_tables:
        op.create_table(
            'assurance_dependency_candidates',
            sa.Column('candidate_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('source_entity_id', sa.String(128), nullable=False),
            sa.Column('destination_entity_id', sa.String(128), nullable=False),
            sa.Column('proposed_relationship', sa.String(64), nullable=False),
            sa.Column('discovery_source', sa.String(64), nullable=False),
            sa.Column('lifecycle_state', sa.String(32), nullable=False, server_default='CANDIDATE'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_dep_candidates_proj_state', 'assurance_dependency_candidates', ['project_id', 'lifecycle_state'])

    # 5. assurance_dependency_conflicts
    if 'assurance_dependency_conflicts' not in existing_tables:
        op.create_table(
            'assurance_dependency_conflicts',
            sa.Column('conflict_id', sa.String(64), primary_key=True),
            sa.Column('dependency_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('conflict_description', sa.Text(), nullable=False),
            sa.Column('conflicting_sources', sa.JSON(), nullable=False),
            sa.Column('resolution_state', sa.String(32), nullable=False, server_default='UNRESOLVED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_dep_conflicts_proj_state', 'assurance_dependency_conflicts', ['project_id', 'resolution_state'])

    # 6. assurance_coverage_records
    if 'assurance_coverage_records' not in existing_tables:
        op.create_table(
            'assurance_coverage_records',
            sa.Column('coverage_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('coverage_status', sa.String(32), nullable=False),
            sa.Column('evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('independent_evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_coverage_proj_obj', 'assurance_coverage_records', ['project_id', 'objective_id'])
        op.create_index('ix_coverage_status', 'assurance_coverage_records', ['coverage_status'])

    # 7. assurance_coverage_gaps
    if 'assurance_coverage_gaps' not in existing_tables:
        op.create_table(
            'assurance_coverage_gaps',
            sa.Column('gap_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('gap_type', sa.String(64), nullable=False),
            sa.Column('affected_entity', sa.String(128), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('evidence', sa.JSON(), nullable=True),
            sa.Column('age_days', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('recommended_validation', sa.String(128), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_coverage_gaps_proj_type', 'assurance_coverage_gaps', ['project_id', 'gap_type'])
        op.create_index('ix_coverage_gaps_entity', 'assurance_coverage_gaps', ['affected_entity'])

    # 8. assurance_blind_spots
    if 'assurance_blind_spots' not in existing_tables:
        op.create_table(
            'assurance_blind_spots',
            sa.Column('blind_spot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('blind_spot_type', sa.String(64), nullable=False),
            sa.Column('target_area', sa.String(128), nullable=False),
            sa.Column('severity_tier', sa.String(32), nullable=False, server_default='MODERATE'),
            sa.Column('rationale', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_blind_spots_proj_type', 'assurance_blind_spots', ['project_id', 'blind_spot_type'])

    # 9. assurance_dependency_profiles
    if 'assurance_dependency_profiles' not in existing_tables:
        op.create_table(
            'assurance_dependency_profiles',
            sa.Column('profile_id', sa.String(64), primary_key=True),
            sa.Column('entity_id', sa.String(128), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('dependent_objectives_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('dependent_assets_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('dependent_claims_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('historical_regressions', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recent_changes', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_freshness', sa.String(32), nullable=False, server_default='FRESH'),
            sa.Column('dependency_centrality_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('unknown_dependencies_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('criticality_tier', sa.String(32), nullable=False, server_default='STANDARD'),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_dep_profiles_proj_entity', 'assurance_dependency_profiles', ['project_id', 'entity_id'])
        op.create_index('ix_dep_profiles_tier', 'assurance_dependency_profiles', ['criticality_tier'])

    # 10. assurance_dependency_centrality
    if 'assurance_dependency_centrality' not in existing_tables:
        op.create_table(
            'assurance_dependency_centrality',
            sa.Column('centrality_id', sa.String(64), primary_key=True),
            sa.Column('entity_id', sa.String(128), nullable=False),
            sa.Column('entity_type', sa.String(32), nullable=False),
            sa.Column('degree_centrality', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('betweenness_centrality', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('in_degree', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('out_degree', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('explanation', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_dep_centrality_entity', 'assurance_dependency_centrality', ['entity_id'])

    # 11. assurance_concentration
    if 'assurance_concentration' not in existing_tables:
        op.create_table(
            'assurance_concentration',
            sa.Column('concentration_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(64), nullable=False),
            sa.Column('dependent_objectives', sa.JSON(), nullable=False),
            sa.Column('dependent_assets', sa.JSON(), nullable=False),
            sa.Column('concentration_ratio', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('revalidation_burden', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_concentration_proj_ctrl', 'assurance_concentration', ['project_id', 'control_id'])

    # 12. assurance_redundancy
    if 'assurance_redundancy' not in existing_tables:
        op.create_table(
            'assurance_redundancy',
            sa.Column('redundancy_id', sa.String(64), primary_key=True),
            sa.Column('objective_id', sa.String(64), nullable=False),
            sa.Column('independent_support_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('correlated_support_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unique_evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_sources', sa.JSON(), nullable=False),
            sa.Column('classification', sa.String(32), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_redundancy_obj', 'assurance_redundancy', ['objective_id'])

    # 13. assurance_topology_drift
    if 'assurance_topology_drift' not in existing_tables:
        op.create_table(
            'assurance_topology_drift',
            sa.Column('drift_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('base_snapshot_id', sa.String(64), nullable=False),
            sa.Column('target_snapshot_id', sa.String(64), nullable=False),
            sa.Column('drift_state', sa.String(32), nullable=False),
            sa.Column('drift_impact', sa.String(32), nullable=False),
            sa.Column('new_dependencies', sa.JSON(), nullable=False),
            sa.Column('removed_dependencies', sa.JSON(), nullable=False),
            sa.Column('changed_dependencies', sa.JSON(), nullable=False),
            sa.Column('coverage_delta', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_topology_drift_proj', 'assurance_topology_drift', ['project_id'])
        op.create_index('ix_topology_drift_snaps', 'assurance_topology_drift', ['base_snapshot_id', 'target_snapshot_id'])

    # 14. assurance_topology_predictions
    if 'assurance_topology_predictions' not in existing_tables:
        op.create_table(
            'assurance_topology_predictions',
            sa.Column('prediction_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('change_sensitivity', sa.String(32), nullable=False, server_default='MODERATE'),
            sa.Column('expected_revalidation_demand', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('recommended_validations', sa.JSON(), nullable=False),
            sa.Column('uncertainty_reduction_potential', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_topology_pred_proj_ent', 'assurance_topology_predictions', ['project_id', 'target_entity_id'])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'assurance_topology_predictions',
        'assurance_topology_drift',
        'assurance_redundancy',
        'assurance_concentration',
        'assurance_dependency_centrality',
        'assurance_dependency_profiles',
        'assurance_blind_spots',
        'assurance_coverage_gaps',
        'assurance_coverage_records',
        'assurance_dependency_conflicts',
        'assurance_dependency_candidates',
        'assurance_dependency_history',
        'assurance_dependencies',
        'assurance_topology_snapshots',
    ]
    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

"""Phase 95: Cascading Change Impact, Assurance Dependency Propagation & Predictive Revalidation Orchestration Engine.

Revision ID: 95a1b2c3d4e5
Revises: 94a1b2c3d4e5
Create Date: 2026-09-18 19:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '95a1b2c3d4e5'
down_revision = '94a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_cascades
    if 'assurance_cascades' not in existing_tables:
        op.create_table(
            'assurance_cascades',
            sa.Column('cascade_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('source_change_id', sa.String(64), nullable=False),
            sa.Column('source_entity_id', sa.String(128), nullable=True),
            sa.Column('analysis_snapshot_id', sa.String(64), nullable=False),
            sa.Column('state', sa.String(32), nullable=False),
            sa.Column('affected_entity_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('affected_control_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('affected_objective_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('affected_evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('affected_assurance_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('affected_path_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('direct_impact_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('indirect_impact_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('potential_impact_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unknown_impact_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='95.1'),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='1.0'),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('summary', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_cascades_project_env', 'assurance_cascades', ['project_id', 'environment_id'])
        op.create_index('ix_assurance_cascades_source_state', 'assurance_cascades', ['source_change_id', 'state'])
        op.create_index('ix_assurance_cascades_snapshot', 'assurance_cascades', ['knowledge_snapshot_id'])

    # 2. assurance_cascade_steps
    if 'assurance_cascade_steps' not in existing_tables:
        op.create_table(
            'assurance_cascade_steps',
            sa.Column('cascade_step_id', sa.String(64), primary_key=True),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('source_entity', sa.String(128), nullable=False),
            sa.Column('destination_entity', sa.String(128), nullable=False),
            sa.Column('relationship_type', sa.String(64), nullable=False),
            sa.Column('impact_type', sa.String(32), nullable=False),
            sa.Column('depth', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('change_refs', sa.JSON(), nullable=True),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_cascade_steps_cascade_depth', 'assurance_cascade_steps', ['cascade_id', 'depth'])
        op.create_index('ix_cascade_steps_source_dest', 'assurance_cascade_steps', ['source_entity', 'destination_entity'])

    # 3. change_windows
    if 'change_windows' not in existing_tables:
        op.create_table(
            'change_windows',
            sa.Column('window_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('window_start', sa.DateTime(timezone=True), nullable=False),
            sa.Column('window_end', sa.DateTime(timezone=True), nullable=False),
            sa.Column('event_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('events', sa.JSON(), nullable=False),
            sa.Column('correlation_reason', sa.Text(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('is_closed', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_change_windows_proj_env', 'change_windows', ['project_id', 'environment_id'])
        op.create_index('ix_change_windows_time', 'change_windows', ['window_start', 'window_end'])

    # 4. change_correlations
    if 'change_correlations' not in existing_tables:
        op.create_table(
            'change_correlations',
            sa.Column('correlation_id', sa.String(64), primary_key=True),
            sa.Column('window_id', sa.String(64), nullable=False),
            sa.Column('source_change_id', sa.String(64), nullable=False),
            sa.Column('target_change_id', sa.String(64), nullable=False),
            sa.Column('correlation_type', sa.String(64), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_change_correlations_window', 'change_correlations', ['window_id'])
        op.create_index('ix_change_correlations_changes', 'change_correlations', ['source_change_id', 'target_change_id'])

    # 5. assurance_boundaries
    if 'assurance_boundaries' not in existing_tables:
        op.create_table(
            'assurance_boundaries',
            sa.Column('assurance_boundary_id', sa.String(64), primary_key=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('assets', sa.JSON(), nullable=False),
            sa.Column('routes', sa.JSON(), nullable=False),
            sa.Column('endpoints', sa.JSON(), nullable=False),
            sa.Column('parameters', sa.JSON(), nullable=False),
            sa.Column('auth_contexts', sa.JSON(), nullable=False),
            sa.Column('controls', sa.JSON(), nullable=False),
            sa.Column('environments', sa.JSON(), nullable=False),
            sa.Column('boundary_version', sa.String(32), nullable=False, server_default='1.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_boundaries_proj_assurance', 'assurance_boundaries', ['project_id', 'assurance_id'])

    # 6. assurance_impact_records
    if 'assurance_impact_records' not in existing_tables:
        op.create_table(
            'assurance_impact_records',
            sa.Column('impact_record_id', sa.String(64), primary_key=True),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('impact_class', sa.String(32), nullable=False),
            sa.Column('boundary_overlap', sa.JSON(), nullable=True),
            sa.Column('affected_controls', sa.JSON(), nullable=False),
            sa.Column('affected_objectives', sa.JSON(), nullable=False),
            sa.Column('affected_evidence', sa.JSON(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_impact_cascade', 'assurance_impact_records', ['cascade_id', 'assurance_id'])
        op.create_index('ix_assurance_impact_class', 'assurance_impact_records', ['project_id', 'impact_class'])

    # 7. assurance_blast_radius
    if 'assurance_blast_radius' not in existing_tables:
        op.create_table(
            'assurance_blast_radius',
            sa.Column('blast_radius_id', sa.String(64), primary_key=True),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('directly_affected', sa.JSON(), nullable=False),
            sa.Column('indirectly_affected', sa.JSON(), nullable=False),
            sa.Column('potentially_affected', sa.JSON(), nullable=False),
            sa.Column('unknown_affected', sa.JSON(), nullable=False),
            sa.Column('affected_assets', sa.JSON(), nullable=False),
            sa.Column('affected_controls', sa.JSON(), nullable=False),
            sa.Column('affected_objectives', sa.JSON(), nullable=False),
            sa.Column('affected_evidence', sa.JSON(), nullable=False),
            sa.Column('affected_findings', sa.JSON(), nullable=False),
            sa.Column('affected_paths', sa.JSON(), nullable=False),
            sa.Column('affected_posture_dimensions', sa.JSON(), nullable=False),
            sa.Column('total_affected_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_blast_radius_cascade', 'assurance_blast_radius', ['cascade_id'])
        op.create_index('ix_blast_radius_project', 'assurance_blast_radius', ['project_id'])

    # 8. cascade_revalidation_plans
    if 'cascade_revalidation_plans' not in existing_tables:
        op.create_table(
            'cascade_revalidation_plans',
            sa.Column('plan_id', sa.String(64), primary_key=True),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('objective_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validation_objectives', sa.JSON(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='DRAFT'),
            sa.Column('total_estimated_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('total_expected_info_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('scheduler_batch_id', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_cascade_plans_cascade', 'cascade_revalidation_plans', ['cascade_id'])
        op.create_index('ix_cascade_plans_status', 'cascade_revalidation_plans', ['project_id', 'status'])

    # 9. cascade_validation_dependencies
    if 'cascade_validation_dependencies' not in existing_tables:
        op.create_table(
            'cascade_validation_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('plan_id', sa.String(64), nullable=False),
            sa.Column('source_validation_id', sa.String(64), nullable=False),
            sa.Column('destination_validation_id', sa.String(64), nullable=False),
            sa.Column('dependency_type', sa.String(32), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_cascade_deps_plan', 'cascade_validation_dependencies', ['plan_id'])
        op.create_index('ix_cascade_deps_src_dest', 'cascade_validation_dependencies', ['source_validation_id', 'destination_validation_id'])

    # 10. cascade_predictions
    if 'cascade_predictions' not in existing_tables:
        op.create_table(
            'cascade_predictions',
            sa.Column('prediction_id', sa.String(64), primary_key=True),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('change_type', sa.String(64), nullable=False),
            sa.Column('predicted_categories', sa.JSON(), nullable=False),
            sa.Column('estimated_workload', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('historical_basis', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_cascade_predictions_cascade', 'cascade_predictions', ['cascade_id'])
        op.create_index('ix_cascade_predictions_proj_change', 'cascade_predictions', ['project_id', 'change_type'])

    # 11. cascade_prediction_outcomes
    if 'cascade_prediction_outcomes' not in existing_tables:
        op.create_table(
            'cascade_prediction_outcomes',
            sa.Column('outcome_id', sa.String(64), primary_key=True),
            sa.Column('prediction_id', sa.String(64), nullable=False),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('actual_validation_demand', sa.JSON(), nullable=False),
            sa.Column('precision', sa.Float(), nullable=True),
            sa.Column('recall', sa.Float(), nullable=True),
            sa.Column('unnecessary_revalidations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('missed_revalidations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_prediction_outcomes_prediction', 'cascade_prediction_outcomes', ['prediction_id'])
        op.create_index('ix_prediction_outcomes_cascade', 'cascade_prediction_outcomes', ['cascade_id'])

    # 12. cascade_contradictions
    if 'cascade_contradictions' not in existing_tables:
        op.create_table(
            'cascade_contradictions',
            sa.Column('contradiction_id', sa.String(64), primary_key=True),
            sa.Column('cascade_id', sa.String(64), nullable=False),
            sa.Column('entity_id', sa.String(128), nullable=False),
            sa.Column('conflict_description', sa.Text(), nullable=False),
            sa.Column('sources', sa.JSON(), nullable=False),
            sa.Column('resolution_type', sa.String(32), nullable=False, server_default='UNRESOLVED'),
            sa.Column('resolution_details', sa.JSON(), nullable=True),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_cascade_contradictions_cascade', 'cascade_contradictions', ['cascade_id'])
        op.create_index('ix_cascade_contradictions_entity', 'cascade_contradictions', ['entity_id'])


def downgrade() -> None:
    tables = [
        'cascade_contradictions',
        'cascade_prediction_outcomes',
        'cascade_predictions',
        'cascade_validation_dependencies',
        'cascade_revalidation_plans',
        'assurance_blast_radius',
        'assurance_impact_records',
        'assurance_boundaries',
        'change_correlations',
        'change_windows',
        'assurance_cascade_steps',
        'assurance_cascades',
    ]
    for table in tables:
        op.drop_table(table)

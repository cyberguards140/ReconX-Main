"""Phase 81: Security Simulation, Attack-Path Modeling & Controlled Exposure Graph Engine (SESE).

Revision ID: 7e8f9a0b1c2d
Revises: 6d7e8f9a0b1c
Create Date: 2026-09-14 17:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '7e8f9a0b1c2d'
down_revision = '6d7e8f9a0b1c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Determine JSON type based on dialect
    is_postgres = bind.dialect.name == 'postgresql'
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_postgres else sa.JSON()

    # 1. sese_exposure_paths
    if 'sese_exposure_paths' not in existing_tables:
        op.create_table(
            'sese_exposure_paths',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('name', sa.String(255), nullable=False),
            sa.Column('objective', sa.String(64), nullable=False),
            sa.Column('source_entity_id', sa.String(128), nullable=False),
            sa.Column('source_entity_type', sa.String(64), nullable=False),
            sa.Column('destination_entity_id', sa.String(128), nullable=False),
            sa.Column('destination_entity_type', sa.String(64), nullable=False),
            sa.Column('path_state', sa.String(32), nullable=False, index=True, server_default='HYPOTHETICAL'),
            sa.Column('path_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('path_depth', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('learning_snapshot_id', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. sese_path_steps
    if 'sese_path_steps' not in existing_tables:
        op.create_table(
            'sese_path_steps',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('path_id', sa.String(64), sa.ForeignKey('sese_exposure_paths.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('step_index', sa.Integer(), nullable=False),
            sa.Column('source_node_id', sa.String(128), nullable=False),
            sa.Column('source_node_type', sa.String(64), nullable=False),
            sa.Column('target_node_id', sa.String(128), nullable=False),
            sa.Column('target_node_type', sa.String(64), nullable=False),
            sa.Column('transition_relationship', sa.String(64), nullable=False),
            sa.Column('finding_id', sa.String(64), nullable=True),
            sa.Column('strategy_id', sa.String(64), nullable=True),
            sa.Column('epistemic_level', sa.String(32), nullable=False, server_default='HYPOTHETICAL'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. sese_path_preconditions
    if 'sese_path_preconditions' not in existing_tables:
        op.create_table(
            'sese_path_preconditions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('step_id', sa.String(64), sa.ForeignKey('sese_path_steps.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('precondition_type', sa.String(64), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('evidence_id', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. sese_path_evidence_links
    if 'sese_path_evidence_links' not in existing_tables:
        op.create_table(
            'sese_path_evidence_links',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('path_id', sa.String(64), sa.ForeignKey('sese_exposure_paths.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('step_id', sa.String(64), sa.ForeignKey('sese_path_steps.id', ondelete='CASCADE'), nullable=True, index=True),
            sa.Column('evidence_id', sa.String(64), nullable=False),
            sa.Column('evidence_type', sa.String(64), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('is_negative', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. sese_path_scores
    if 'sese_path_scores' not in existing_tables:
        op.create_table(
            'sese_path_scores',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('path_id', sa.String(64), sa.ForeignKey('sese_exposure_paths.id', ondelete='CASCADE'), unique=True, nullable=False, index=True),
            sa.Column('overall_score', sa.Float(), nullable=False),
            sa.Column('path_confidence', sa.Float(), nullable=False),
            sa.Column('evidence_confidence', sa.Float(), nullable=False),
            sa.Column('prerequisite_confidence', sa.Float(), nullable=False),
            sa.Column('impact_confidence', sa.Float(), nullable=False),
            sa.Column('verification_confidence', sa.Float(), nullable=False),
            sa.Column('exploitability', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('impact_category', sa.String(64), nullable=False),
            sa.Column('blast_radius_assets', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('blast_radius_endpoints', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('blast_radius_data_classes', json_type, nullable=False),
            sa.Column('score_rationale', sa.Text(), nullable=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. sese_path_state_history
    if 'sese_path_state_history' not in existing_tables:
        op.create_table(
            'sese_path_state_history',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('path_id', sa.String(64), sa.ForeignKey('sese_exposure_paths.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('transition_reason', sa.Text(), nullable=False),
            sa.Column('actor', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. sese_simulation_runs
    if 'sese_simulation_runs' not in existing_tables:
        op.create_table(
            'sese_simulation_runs',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('path_id', sa.String(64), sa.ForeignKey('sese_exposure_paths.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('template_id', sa.String(64), nullable=True),
            sa.Column('run_state', sa.String(32), nullable=False, server_default='CREATED'),
            sa.Column('policy_verdict', sa.String(32), nullable=False, server_default='PENDING'),
            sa.Column('policy_reason', sa.Text(), nullable=True),
            sa.Column('requests_used', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('time_seconds_used', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('risk_score_consumed', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 8. sese_simulation_steps
    if 'sese_simulation_steps' not in existing_tables:
        op.create_table(
            'sese_simulation_steps',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('simulation_run_id', sa.String(64), sa.ForeignKey('sese_simulation_runs.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('step_index', sa.Integer(), nullable=False),
            sa.Column('action_type', sa.String(64), nullable=False),
            sa.Column('auth_context_id', sa.String(64), nullable=True),
            sa.Column('request_fingerprint', sa.String(64), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='PENDING'),
            sa.Column('result_summary', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. sese_simulation_templates
    if 'sese_simulation_templates' not in existing_tables:
        op.create_table(
            'sese_simulation_templates',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('objective', sa.String(64), nullable=False),
            sa.Column('allowed_actions', json_type, nullable=False),
            sa.Column('required_auth_type', sa.String(64), nullable=True),
            sa.Column('policy_requirements', json_type, nullable=True),
            sa.Column('risk_class', sa.String(32), nullable=False, server_default='SAFE'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 10. sese_simulation_budgets
    if 'sese_simulation_budgets' not in existing_tables:
        op.create_table(
            'sese_simulation_budgets',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), unique=True, nullable=False, index=True),
            sa.Column('max_requests_per_simulation', sa.Integer(), nullable=False, server_default='20'),
            sa.Column('max_seconds_per_simulation', sa.Float(), nullable=False, server_default='60.0'),
            sa.Column('max_retries', sa.Integer(), nullable=False, server_default='2'),
            sa.Column('max_concurrent_simulations', sa.Integer(), nullable=False, server_default='3'),
            sa.Column('max_risk_budget', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 11. sese_path_comparisons
    if 'sese_path_comparisons' not in existing_tables:
        op.create_table(
            'sese_path_comparisons',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('baseline_snapshot_id', sa.String(64), nullable=False),
            sa.Column('current_snapshot_id', sa.String(64), nullable=False),
            sa.Column('new_paths_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('resolved_paths_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('regressed_paths_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('diff_summary', json_type, nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 12. sese_path_feedback
    if 'sese_path_feedback' not in existing_tables:
        op.create_table(
            'sese_path_feedback',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('path_id', sa.String(64), sa.ForeignKey('sese_exposure_paths.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('reviewer_id', sa.String(64), nullable=False),
            sa.Column('action', sa.String(32), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('contradiction_flag', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    tables = [
        'sese_path_feedback',
        'sese_path_comparisons',
        'sese_simulation_budgets',
        'sese_simulation_templates',
        'sese_simulation_steps',
        'sese_simulation_runs',
        'sese_path_state_history',
        'sese_path_scores',
        'sese_path_evidence_links',
        'sese_path_preconditions',
        'sese_path_steps',
        'sese_exposure_paths',
    ]
    for table in tables:
        op.drop_table(table)

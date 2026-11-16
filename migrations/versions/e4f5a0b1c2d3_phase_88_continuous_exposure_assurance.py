"""Phase 88: Continuous Exposure Assurance & Decision Intelligence.

Revision ID: e4f5a0b1c2d3
Revises: d3e4f5a0b1c2
Create Date: 2026-09-16 19:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'e4f5a0b1c2d3'
down_revision = 'd3e4f5a0b1c2'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_records
    if 'assurance_records' not in existing_tables:
        op.create_table(
            'assurance_records',
            sa.Column('assurance_id', sa.String(64), primary_key=True),
            sa.Column('subject_id', sa.String(64), nullable=False, index=True),
            sa.Column('subject_type', sa.String(32), nullable=False, index=True),
            sa.Column('control_id', sa.String(64), nullable=True, index=True),
            sa.Column('state', sa.String(32), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('evidence_assurance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('validation_assurance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('control_assurance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('coverage_assurance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('freshness_assurance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('scope_assurance', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('freshness_state', sa.String(32), nullable=False, server_default='FRESH'),
            sa.Column('evidence_ids', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('validation_ids', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='v1.0'),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True, server_default='default'),
            sa.Column('metadata_payload', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. assurance_history
    if 'assurance_history' not in existing_tables:
        op.create_table(
            'assurance_history',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('assurance_id', sa.String(64), sa.ForeignKey('assurance_records.assurance_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('previous_confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('new_confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('trigger_event', sa.String(64), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='v1.0'),
            sa.Column('actor', sa.String(64), nullable=False, server_default='system'),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 3. assurance_dependencies
    if 'assurance_dependencies' not in existing_tables:
        op.create_table(
            'assurance_dependencies',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('upstream_id', sa.String(64), nullable=False, index=True),
            sa.Column('upstream_type', sa.String(32), nullable=False),
            sa.Column('downstream_id', sa.String(64), nullable=False, index=True),
            sa.Column('downstream_type', sa.String(32), nullable=False),
            sa.Column('dependency_strength', sa.String(32), nullable=False, server_default='STRONG'),
            sa.Column('metadata_payload', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. security_decisions
    if 'security_decisions' not in existing_tables:
        op.create_table(
            'security_decisions',
            sa.Column('decision_id', sa.String(64), primary_key=True),
            sa.Column('subject_id', sa.String(64), nullable=False, index=True),
            sa.Column('subject_type', sa.String(32), nullable=False),
            sa.Column('decision', sa.String(32), nullable=False, index=True),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('supporting_evidence', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('policy', sa.String(64), nullable=False, server_default=''),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='v1.0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('superseded_by', sa.String(64), nullable=True),
            sa.Column('escalation_level', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True, server_default='default'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 5. decision_traces
    if 'decision_traces' not in existing_tables:
        op.create_table(
            'decision_traces',
            sa.Column('trace_id', sa.String(64), primary_key=True),
            sa.Column('decision_id', sa.String(64), sa.ForeignKey('security_decisions.decision_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('step_number', sa.Integer(), nullable=False),
            sa.Column('step_type', sa.String(64), nullable=False),
            sa.Column('description', sa.Text(), nullable=False, server_default=''),
            sa.Column('input_payload', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('output_payload', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. validation_queue
    if 'validation_queue' not in existing_tables:
        op.create_table(
            'validation_queue',
            sa.Column('queue_id', sa.String(64), primary_key=True),
            sa.Column('decision_id', sa.String(64), nullable=True, index=True),
            sa.Column('objective_id', sa.String(64), nullable=True, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_type', sa.String(32), nullable=False),
            sa.Column('target_scope', sa.String(256), nullable=False),
            sa.Column('validation_class', sa.String(32), nullable=False, server_default='LOW_IMPACT'),
            sa.Column('validation_template', sa.String(64), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='PROPOSED'),
            sa.Column('priority_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('expected_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('requires_human_approval', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('approved_by', sa.String(64), nullable=True),
            sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('rejected_by', sa.String(64), nullable=True),
            sa.Column('rejected_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('rejection_reason', sa.Text(), nullable=True),
            sa.Column('campaign_id', sa.String(64), nullable=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True, server_default='default'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. validation_objectives
    if 'validation_objectives' not in existing_tables:
        op.create_table(
            'validation_objectives',
            sa.Column('objective_id', sa.String(64), primary_key=True),
            sa.Column('title', sa.String(256), nullable=False),
            sa.Column('description', sa.Text(), nullable=False, server_default=''),
            sa.Column('subject_id', sa.String(64), nullable=False, index=True),
            sa.Column('subject_type', sa.String(32), nullable=False),
            sa.Column('expected_uncertainty_reduction', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('target_assurance_state', sa.String(32), nullable=False, server_default='ASSURED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. assurance_debt
    if 'assurance_debt' not in existing_tables:
        op.create_table(
            'assurance_debt',
            sa.Column('debt_id', sa.String(64), primary_key=True),
            sa.Column('subject_id', sa.String(64), nullable=False, index=True),
            sa.Column('subject_type', sa.String(32), nullable=False),
            sa.Column('debt_type', sa.String(64), nullable=False, index=True),
            sa.Column('severity', sa.String(32), nullable=False, server_default='MEDIUM'),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='CREATED'),
            sa.Column('uncertainty_score', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True, server_default='default'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    if 'assurance_debt' in existing_tables:
        op.drop_table('assurance_debt')
    if 'validation_objectives' in existing_tables:
        op.drop_table('validation_objectives')
    if 'validation_queue' in existing_tables:
        op.drop_table('validation_queue')
    if 'decision_traces' in existing_tables:
        op.drop_table('decision_traces')
    if 'security_decisions' in existing_tables:
        op.drop_table('security_decisions')
    if 'assurance_dependencies' in existing_tables:
        op.drop_table('assurance_dependencies')
    if 'assurance_history' in existing_tables:
        op.drop_table('assurance_history')
    if 'assurance_records' in existing_tables:
        op.drop_table('assurance_records')

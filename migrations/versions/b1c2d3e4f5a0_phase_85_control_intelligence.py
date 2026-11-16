"""Phase 85: Security Control Intelligence, Control-Effectiveness Modeling & Continuous Assurance Engine (HCIE & HCAE).

Revision ID: b1c2d3e4f5a0
Revises: a0b1c2d3e4f5
Create Date: 2026-09-16 12:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b1c2d3e4f5a0'
down_revision = 'a0b1c2d3e4f5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. security_controls
    if 'security_controls' not in existing_tables:
        op.create_table(
            'security_controls',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), sa.ForeignKey('environments.id', ondelete='CASCADE'), nullable=True, index=True),
            sa.Column('project_id', sa.String(64), nullable=True, index=True),
            sa.Column('target_id', sa.String(64), nullable=True, index=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('category', sa.String(64), nullable=False, index=True),
            sa.Column('description', sa.Text(), nullable=False, server_default=''),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='UNKNOWN'),
            sa.Column('assurance_state', sa.String(32), nullable=False, index=True, server_default='UNASSURED'),
            sa.Column('owner', sa.String(128), nullable=False, server_default='security-team'),
            sa.Column('scope_type', sa.String(32), nullable=False, server_default='TARGET'),
            sa.Column('scope_id', sa.String(128), nullable=False, server_default='*'),
            sa.Column('effectiveness_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('assurance_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('coverage_percentage', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('consistency_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('freshness_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('reliability', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('regression_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validity_window_days', sa.Integer(), nullable=False, server_default='30'),
            sa.Column('is_systemic', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('criticality_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('last_observed_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_changed_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('last_reassessed_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. control_observations
    if 'control_observations' not in existing_tables:
        op.create_table(
            'control_observations',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('asset_id', sa.String(64), nullable=True, index=True),
            sa.Column('endpoint_id', sa.String(128), nullable=True),
            sa.Column('observation_type', sa.String(64), nullable=False),
            sa.Column('observed_state', sa.String(64), nullable=False),
            sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('raw_data_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. control_validations
    if 'control_validations' not in existing_tables:
        op.create_table(
            'control_validations',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('asset_id', sa.String(64), nullable=True),
            sa.Column('endpoint_id', sa.String(128), nullable=True),
            sa.Column('result', sa.String(32), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('validation_method', sa.String(64), nullable=False, server_default='EMPIRICAL_PROBE'),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('validated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. control_coverage_records
    if 'control_coverage_records' not in existing_tables:
        op.create_table(
            'control_coverage_records',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('total_entities', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('covered_entities', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unknown_entities', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('not_applicable_entities', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('coverage_ratio', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('entities_covered_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('entities_uncovered_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. control_assurance_records
    if 'control_assurance_records' not in existing_tables:
        op.create_table(
            'control_assurance_records',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('assurance_state', sa.String(32), nullable=False),
            sa.Column('assurance_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('evidence_quality_factor', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('validation_confidence_factor', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('coverage_factor', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('freshness_factor', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('consistency_factor', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('assurance_debt_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('debt_reasons_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. control_dependencies
    if 'control_dependencies' not in existing_tables:
        op.create_table(
            'control_dependencies',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('dependent_entity_type', sa.String(64), nullable=False),
            sa.Column('dependent_entity_id', sa.String(128), nullable=False, index=True),
            sa.Column('relationship', sa.String(64), nullable=False),
            sa.Column('criticality_weight', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. control_risk_assessments
    if 'control_risk_assessments' not in existing_tables:
        op.create_table(
            'control_risk_assessments',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('blast_radius_targets', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blast_radius_assets', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blast_radius_endpoints', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blast_radius_findings', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blast_radius_paths', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('risk_contribution_percentage', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('hypothetical_paths_exposed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('counterfactual_state', sa.String(32), nullable=False, server_default='CONTROL_PRESENT'),
            sa.Column('assessed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. control_exceptions
    if 'control_exceptions' not in existing_tables:
        op.create_table(
            'control_exceptions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('scope_pattern', sa.String(128), nullable=False, server_default='*'),
            sa.Column('owner', sa.String(128), nullable=False),
            sa.Column('approved_by', sa.String(128), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. control_timeline_events
    if 'control_timeline_events' not in existing_tables:
        op.create_table(
            'control_timeline_events',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('security_controls.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('event_type', sa.String(64), nullable=False),
            sa.Column('from_state', sa.String(32), nullable=True),
            sa.Column('to_state', sa.String(32), nullable=True),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('actor', sa.String(128), nullable=False, server_default='system'),
            sa.Column('evidence_ref', sa.String(128), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 10. control_snapshots
    if 'control_snapshots' not in existing_tables:
        op.create_table(
            'control_snapshots',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('total_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('effective_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('partially_effective_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('inconsistent_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('regressed_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('failed_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('stale_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unknown_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('average_effectiveness', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('average_assurance', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('total_assurance_debt', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('portfolio_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('captured_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    op.drop_table('control_snapshots')
    op.drop_table('control_timeline_events')
    op.drop_table('control_exceptions')
    op.drop_table('control_risk_assessments')
    op.drop_table('control_dependencies')
    op.drop_table('control_assurance_records')
    op.drop_table('control_coverage_records')
    op.drop_table('control_validations')
    op.drop_table('control_observations')
    op.drop_table('security_controls')

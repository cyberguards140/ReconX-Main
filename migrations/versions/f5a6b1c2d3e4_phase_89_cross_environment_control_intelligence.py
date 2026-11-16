"""Phase 89: Cross-Environment Security Intelligence, Control Effectiveness & Assurance Analytics.

Revision ID: f5a6b1c2d3e4
Revises: e4f5a0b1c2d3
Create Date: 2026-09-16 20:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f5a6b1c2d3e4'
down_revision = 'e4f5a0b1c2d3'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. control_definitions
    if 'control_definitions' not in existing_tables:
        op.create_table(
            'control_definitions',
            sa.Column('control_id', sa.String(64), primary_key=True, index=True),
            sa.Column('canonical_name', sa.String(128), nullable=False, unique=True, index=True),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('category', sa.String(64), nullable=False, index=True),
            sa.Column('objective', sa.Text(), nullable=False),
            sa.Column('implementation_requirements', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('validation_requirements', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('environment_scope', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('policy', sa.String(64), nullable=False, server_default='default_policy'),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('version', sa.String(16), nullable=False, server_default='v1'),
            sa.Column('supersedes', sa.String(64), nullable=True),
            sa.Column('superseded_by', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. control_implementations
    if 'control_implementations' not in existing_tables:
        op.create_table(
            'control_implementations',
            sa.Column('implementation_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('state', sa.String(32), nullable=False, index=True),
            sa.Column('target_type', sa.String(64), nullable=False),
            sa.Column('target_id', sa.String(128), nullable=False, index=True),
            sa.Column('component_path', sa.String(256), nullable=False),
            sa.Column('configuration_payload', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ctrl_impl_env_target', 'control_implementations', ['control_id', 'environment_id', 'target_id'])

    # 3. control_effectiveness_records
    if 'control_effectiveness_records' not in existing_tables:
        op.create_table(
            'control_effectiveness_records',
            sa.Column('effectiveness_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('state', sa.String(32), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('evidence_ids', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('validation_ids', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('inheritance_type', sa.String(32), nullable=False, server_default='DIRECT'),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('validated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ctrl_eff_env_state', 'control_effectiveness_records', ['control_id', 'environment_id', 'state'])

    # 4. control_environment_mappings
    if 'control_environment_mappings' not in existing_tables:
        op.create_table(
            'control_environment_mappings',
            sa.Column('mapping_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('is_shared', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('shared_with_environments', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('mapping_status', sa.String(32), nullable=False, server_default='CONFIRMED'),
            sa.Column('reviewed_by', sa.String(64), nullable=True),
            sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 5. cross_env_control_dependencies
    if 'cross_env_control_dependencies' not in existing_tables:
        op.create_table(
            'cross_env_control_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True, index=True),
            sa.Column('upstream_control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('downstream_control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('dependency_type', sa.String(32), nullable=False, server_default='STRUCTURAL'),
            sa.Column('strength', sa.String(32), nullable=False, server_default='STRONG'),
            sa.Column('is_cross_environment', sa.Boolean(), nullable=False, server_default='0'),
        )

    # 6. control_ownership_records
    if 'control_ownership_records' not in existing_tables:
        op.create_table(
            'control_ownership_records',
            sa.Column('ownership_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('control_owner', sa.String(128), nullable=False),
            sa.Column('team', sa.String(128), nullable=False),
            sa.Column('service_owner', sa.String(128), nullable=True),
            sa.Column('environment_owner', sa.String(128), nullable=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. cross_env_control_exceptions
    if 'cross_env_control_exceptions' not in existing_tables:
        op.create_table(
            'cross_env_control_exceptions',
            sa.Column('exception_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('scope', sa.String(256), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('owner', sa.String(128), nullable=False),
            sa.Column('approved_by', sa.String(128), nullable=False),
            sa.Column('approved_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE', index=True),
        )

    # 8. control_regressions
    if 'control_regressions' not in existing_tables:
        op.create_table(
            'control_regressions',
            sa.Column('regression_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('new_state', sa.String(32), nullable=False),
            sa.Column('severity', sa.String(32), nullable=False, server_default='MEDIUM'),
            sa.Column('trigger_event', sa.String(128), nullable=False),
            sa.Column('root_cause', sa.Text(), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 9. control_recoveries
    if 'control_recoveries' not in existing_tables:
        op.create_table(
            'control_recoveries',
            sa.Column('recovery_id', sa.String(64), primary_key=True, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('regression_id', sa.String(64), sa.ForeignKey('control_regressions.regression_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('time_to_detection_hours', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('time_to_validation_hours', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('time_to_recovery_hours', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('recovery_probe_id', sa.String(64), nullable=False),
            sa.Column('recovered_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 10. environment_comparisons
    if 'environment_comparisons' not in existing_tables:
        op.create_table(
            'environment_comparisons',
            sa.Column('comparison_id', sa.String(64), primary_key=True, index=True),
            sa.Column('environment_a', sa.String(64), nullable=False, index=True),
            sa.Column('environment_b', sa.String(64), nullable=False, index=True),
            sa.Column('timestamp_a', sa.DateTime(timezone=True), nullable=False),
            sa.Column('timestamp_b', sa.DateTime(timezone=True), nullable=False),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='v1.0'),
            sa.Column('overall_parity_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('expected_diffs_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unexpected_diffs_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('compared_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 11. parity_drift_events
    if 'parity_drift_events' not in existing_tables:
        op.create_table(
            'parity_drift_events',
            sa.Column('drift_id', sa.String(64), primary_key=True, index=True),
            sa.Column('comparison_id', sa.String(64), sa.ForeignKey('environment_comparisons.comparison_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('control_id', sa.String(64), sa.ForeignKey('control_definitions.control_id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('environment_a', sa.String(64), nullable=False),
            sa.Column('environment_b', sa.String(64), nullable=False),
            sa.Column('state_a', sa.String(32), nullable=False),
            sa.Column('state_b', sa.String(32), nullable=False),
            sa.Column('difference_type', sa.String(32), nullable=False, server_default='UNEXPECTED'),
            sa.Column('severity', sa.String(32), nullable=False, server_default='HIGH'),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 12. control_analytics_snapshots
    if 'control_analytics_snapshots' not in existing_tables:
        op.create_table(
            'control_analytics_snapshots',
            sa.Column('snapshot_id', sa.String(64), primary_key=True, index=True),
            sa.Column('environment_id', sa.String(64), nullable=False, index=True),
            sa.Column('total_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('implemented_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validated_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('effective_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('degraded_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('stale_controls', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evidence_gaps_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recurring_regressions_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('average_stability', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )


def downgrade() -> None:
    op.drop_table('control_analytics_snapshots')
    op.drop_table('parity_drift_events')
    op.drop_table('environment_comparisons')
    op.drop_table('control_recoveries')
    op.drop_table('control_regressions')
    op.drop_table('cross_env_control_exceptions')
    op.drop_table('control_ownership_records')
    op.drop_table('cross_env_control_dependencies')
    op.drop_table('control_environment_mappings')
    op.drop_table('control_effectiveness_records')
    op.drop_table('control_implementations')
    op.drop_table('control_definitions')

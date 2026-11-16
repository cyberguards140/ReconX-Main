"""Phase 82: Continuous Security Posture Management, Exposure Prioritization & Risk Decision Engine (HSPE & HRDE).

Revision ID: 8f9a0b1c2d3e
Revises: 7e8f9a0b1c2d
Create Date: 2026-09-14 18:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '8f9a0b1c2d3e'
down_revision = '7e8f9a0b1c2d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Determine JSON type based on dialect
    is_postgres = bind.dialect.name == 'postgresql'
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_postgres else sa.JSON()

    # 1. posture_snapshots
    if 'posture_snapshots' not in existing_tables:
        op.create_table(
            'posture_snapshots',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('knowledge_snapshot_id', sa.String(64), nullable=True),
            sa.Column('learning_snapshot_id', sa.String(64), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v3.2.0'),
            sa.Column('overall_score', sa.Float(), nullable=False, server_default='100.0'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('state', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('trend', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('is_baseline', sa.Boolean(), nullable=False, server_default=sa.text('0' if not is_postgres else 'false')),
            sa.Column('summary_metadata', json_type, nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 2. posture_dimensions
    if 'posture_dimensions' not in existing_tables:
        op.create_table(
            'posture_dimensions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('snapshot_id', sa.String(64), sa.ForeignKey('posture_snapshots.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('dimension_name', sa.String(64), nullable=False, index=True),
            sa.Column('state', sa.String(32), nullable=False),
            sa.Column('score', sa.Float(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('coverage', sa.Float(), nullable=False),
            sa.Column('evidence_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('finding_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('regression_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('unknown_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('why', sa.Text(), nullable=True),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v3.2.0'),
            sa.Column('last_assessed', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. posture_metrics
    if 'posture_metrics' not in existing_tables:
        op.create_table(
            'posture_metrics',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('dimension_id', sa.String(64), sa.ForeignKey('posture_dimensions.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('metric_key', sa.String(128), nullable=False),
            sa.Column('metric_value', sa.Float(), nullable=False),
            sa.Column('metadata_json', json_type, nullable=True),
        )

    # 4. risk_decisions
    if 'risk_decisions' not in existing_tables:
        op.create_table(
            'risk_decisions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('finding_id', sa.String(64), nullable=False, index=True),
            sa.Column('snapshot_id', sa.String(64), nullable=True, index=True),
            sa.Column('severity', sa.String(32), nullable=False),
            sa.Column('risk_score', sa.Float(), nullable=False),
            sa.Column('priority', sa.String(16), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('candidate_action', sa.String(32), nullable=False),
            sa.Column('explanation', sa.Text(), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='v3.2.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. risk_decision_factors
    if 'risk_decision_factors' not in existing_tables:
        op.create_table(
            'risk_decision_factors',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('decision_id', sa.String(64), sa.ForeignKey('risk_decisions.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('base_risk', sa.Float(), nullable=False),
            sa.Column('asset_factor', sa.Float(), nullable=False),
            sa.Column('exposure_factor', sa.Float(), nullable=False),
            sa.Column('confidence_factor', sa.Float(), nullable=False),
            sa.Column('impact_factor', sa.Float(), nullable=False),
            sa.Column('path_factor', sa.Float(), nullable=False),
            sa.Column('regression_factor', sa.Float(), nullable=False),
            sa.Column('uncertainty_factor', sa.Float(), nullable=False),
            sa.Column('breakdown_json', json_type, nullable=True),
        )

    # 6. risk_decision_history
    if 'risk_decision_history' not in existing_tables:
        op.create_table(
            'risk_decision_history',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('decision_id', sa.String(64), nullable=False, index=True),
            sa.Column('previous_priority', sa.String(16), nullable=True),
            sa.Column('new_priority', sa.String(16), nullable=False),
            sa.Column('adjusted_by', sa.String(64), nullable=False),
            sa.Column('adjustment_reason', sa.Text(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 7. posture_baselines
    if 'posture_baselines' not in existing_tables:
        op.create_table(
            'posture_baselines',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('snapshot_id', sa.String(64), sa.ForeignKey('posture_snapshots.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('baseline_name', sa.String(255), nullable=False),
            sa.Column('established_by', sa.String(64), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('components_metadata', json_type, nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 8. baseline_comparisons
    if 'baseline_comparisons' not in existing_tables:
        op.create_table(
            'baseline_comparisons',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('baseline_id', sa.String(64), sa.ForeignKey('posture_baselines.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('current_snapshot_id', sa.String(64), sa.ForeignKey('posture_snapshots.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('score_delta', sa.Float(), nullable=False),
            sa.Column('drift_findings_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('drift_paths_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('regressions_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('attribution_json', json_type, nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 9. posture_risk_acceptances
    if 'posture_risk_acceptances' not in existing_tables:
        op.create_table(
            'posture_risk_acceptances',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('finding_id', sa.String(64), nullable=False, index=True),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('scope', sa.String(128), nullable=False),
            sa.Column('owner', sa.String(128), nullable=False),
            sa.Column('approved_by', sa.String(128), nullable=False),
            sa.Column('evidence_ref', sa.Text(), nullable=True),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACCEPTED_RISK'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 10. risk_suppressions
    if 'risk_suppressions' not in existing_tables:
        op.create_table(
            'risk_suppressions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('finding_id', sa.String(64), nullable=False, index=True),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('scope', sa.String(128), nullable=False),
            sa.Column('approved_by', sa.String(128), nullable=False),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='SUPPRESSED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )

    # 11. security_debt
    if 'security_debt' not in existing_tables:
        op.create_table(
            'security_debt',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('finding_id', sa.String(64), nullable=False, index=True),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False),
            sa.Column('age_days', sa.Float(), nullable=False),
            sa.Column('age_bucket', sa.String(32), nullable=False, index=True),
            sa.Column('risk_score', sa.Float(), nullable=False),
            sa.Column('priority', sa.String(16), nullable=False),
            sa.Column('status', sa.String(32), nullable=False),
            sa.Column('regressions_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validation_state', sa.String(32), nullable=False, server_default='UNKNOWN'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 12. posture_alerts
    if 'posture_alerts' not in existing_tables:
        op.create_table(
            'posture_alerts',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('alert_type', sa.String(64), nullable=False, index=True),
            sa.Column('alert_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('title', sa.String(255), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('severity', sa.String(32), nullable=False),
            sa.Column('priority', sa.String(16), nullable=False),
            sa.Column('state', sa.String(32), nullable=False, server_default='TRIGGERED', index=True),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_alerted', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('suppression_reason', sa.Text(), nullable=True),
            sa.Column('metadata_json', json_type, nullable=True),
        )

    # 13. posture_alert_history
    if 'posture_alert_history' not in existing_tables:
        op.create_table(
            'posture_alert_history',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('alert_id', sa.String(64), sa.ForeignKey('posture_alerts.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('from_state', sa.String(32), nullable=False),
            sa.Column('to_state', sa.String(32), nullable=False),
            sa.Column('transitioned_by', sa.String(128), nullable=False),
            sa.Column('reason', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Drop strictly tables created in this Phase 82 migration
    tables_to_drop = [
        'posture_alert_history',
        'posture_alerts',
        'security_debt',
        'risk_suppressions',
        'posture_risk_acceptances',
        'baseline_comparisons',
        'posture_baselines',
        'risk_decision_history',
        'risk_decision_factors',
        'risk_decisions',
        'posture_metrics',
        'posture_dimensions',
        'posture_snapshots',
    ]

    for tbl in tables_to_drop:
        if tbl in existing_tables:
            op.drop_table(tbl)

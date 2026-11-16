"""Phase 57: Continuous Security Validation, Temporal Drift & Regression Engine

Revision ID: 2c3d4e5f6a7b
Revises: 1b2c3d4e5f6a
Create Date: 2026-09-13 18:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2c3d4e5f6a7b'
down_revision = '1b2c3d4e5f6a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. security_baselines
    if 'security_baselines' not in existing_tables:
        op.create_table(
            'security_baselines',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('scan_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('scope_version', sa.String(length=32), nullable=False, server_default='1.0.0'),
            sa.Column('scope_hash', sa.String(length=64), nullable=False, index=True),
            sa.Column('policy_version', sa.String(length=32), nullable=False, server_default='1.0.0'),
            sa.Column('engine_version', sa.String(length=32), nullable=False, server_default='3.0.0'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='DRAFT', index=True),
            sa.Column('snapshot_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('validation_errors_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('is_trusted', sa.Boolean(), nullable=False, server_default=sa.text('false'), index=True),
            sa.Column('validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. security_baseline_assets
    if 'security_baseline_assets' not in existing_tables:
        op.create_table(
            'security_baseline_assets',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('baseline_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('asset_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('entity_id', sa.String(length=255), nullable=False, index=True),
            sa.Column('label', sa.String(length=255), nullable=False),
            sa.Column('exposure', sa.String(length=50), nullable=False, server_default='INTERNAL'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. security_baseline_findings
    if 'security_baseline_findings' not in existing_tables:
        op.create_table(
            'security_baseline_findings',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('baseline_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('finding_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('vulnerability_class', sa.String(length=64), nullable=False, index=True),
            sa.Column('severity', sa.String(length=20), nullable=False, server_default='MEDIUM'),
            sa.Column('confidence', sa.String(length=20), nullable=False, server_default='MEDIUM'),
            sa.Column('status', sa.String(length=30), nullable=False, server_default='ACTIVE', index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. temporal_security_events
    if 'temporal_security_events' not in existing_tables:
        op.create_table(
            'temporal_security_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('baseline_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('event_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('entity_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('entity_id', sa.String(length=255), nullable=False, index=True),
            sa.Column('actor', sa.String(length=64), nullable=False, server_default='HORIZON_TEMPORAL_ENGINE'),
            sa.Column('source', sa.String(length=64), nullable=False, server_default='DIFFERENTIAL_SCAN'),
            sa.Column('previous_state_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('new_state_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('evidence_refs_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 5. security_deltas
    if 'security_deltas' not in existing_tables:
        op.create_table(
            'security_deltas',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('baseline_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('scan_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('delta_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('total_added', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('total_removed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('total_changed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('risk_delta', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('summary_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 6. endpoint_drift_events
    if 'endpoint_drift_events' not in existing_tables:
        op.create_table(
            'endpoint_drift_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('delta_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('endpoint', sa.String(length=2048), nullable=False, index=True),
            sa.Column('http_method', sa.String(length=10), nullable=False, server_default='GET', index=True),
            sa.Column('drift_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('classification', sa.String(length=32), nullable=False, server_default='BENIGN', index=True),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 7. api_drift_events
    if 'api_drift_events' not in existing_tables:
        op.create_table(
            'api_drift_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('delta_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('path', sa.String(length=2048), nullable=False, index=True),
            sa.Column('http_method', sa.String(length=10), nullable=False, server_default='GET', index=True),
            sa.Column('drift_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('is_security_relevant', sa.Boolean(), nullable=False, server_default=sa.text('false'), index=True),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 8. finding_lifecycle_events
    if 'finding_lifecycle_events' not in existing_tables:
        op.create_table(
            'finding_lifecycle_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('finding_fingerprint', sa.String(length=64), nullable=False, index=True),
            sa.Column('previous_lifecycle_state', sa.String(length=32), nullable=False, index=True),
            sa.Column('new_lifecycle_state', sa.String(length=32), nullable=False, index=True),
            sa.Column('reason', sa.String(length=255), nullable=False),
            sa.Column('fresh_evidence_id', sa.String(length=36), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 9. risk_regression_events
    if 'risk_regression_events' not in existing_tables:
        op.create_table(
            'risk_regression_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('delta_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('baseline_risk', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('current_risk', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('risk_delta', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('direction', sa.String(length=20), nullable=False, server_default='UNCHANGED', index=True),
            sa.Column('drivers_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 10. security_control_states
    if 'security_control_states' not in existing_tables:
        op.create_table(
            'security_control_states',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('control_name', sa.String(length=64), nullable=False, index=True),
            sa.Column('target_endpoint', sa.String(length=2048), nullable=False, index=True),
            sa.Column('baseline_state', sa.String(length=64), nullable=False),
            sa.Column('current_state', sa.String(length=64), nullable=False),
            sa.Column('regression_detected', sa.Boolean(), nullable=False, server_default=sa.text('false'), index=True),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 11. workflow_regression_events
    if 'workflow_regression_events' not in existing_tables:
        op.create_table(
            'workflow_regression_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('workflow_name', sa.String(length=128), nullable=False, index=True),
            sa.Column('regression_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('severity', sa.String(length=20), nullable=False, server_default='MEDIUM', index=True),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 12. identity_drift_events
    if 'identity_drift_events' not in existing_tables:
        op.create_table(
            'identity_drift_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('identity_name', sa.String(length=128), nullable=False, index=True),
            sa.Column('role_name', sa.String(length=64), nullable=False, index=True),
            sa.Column('drift_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 13. evidence_freshness_records
    if 'evidence_freshness_records' not in existing_tables:
        op.create_table(
            'evidence_freshness_records',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('evidence_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('evidence_type', sa.String(length=50), nullable=False, index=True),
            sa.Column('state', sa.String(length=32), nullable=False, server_default='FRESH', index=True),
            sa.Column('ttl_seconds', sa.Integer(), nullable=False, server_default='86400'),
            sa.Column('last_observed_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 14. differential_scan_runs
    if 'differential_scan_runs' not in existing_tables:
        op.create_table(
            'differential_scan_runs',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('baseline_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('scan_scope_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('changed_surface_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('validation_plan_id', sa.String(length=36), nullable=True),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='COMPLETED', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 15. change_impact_records
    if 'change_impact_records' not in existing_tables:
        op.create_table(
            'change_impact_records',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('delta_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('changed_entity_id', sa.String(length=255), nullable=False, index=True),
            sa.Column('affected_endpoints_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('affected_findings_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('affected_paths_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('affected_risk_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 16. security_timeline_events
    if 'security_timeline_events' not in existing_tables:
        op.create_table(
            'security_timeline_events',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
            sa.Column('event_category', sa.String(length=50), nullable=False, index=True),
            sa.Column('title', sa.String(length=255), nullable=False),
            sa.Column('description', sa.Text(), nullable=False, server_default=''),
            sa.Column('evidence_id', sa.String(length=64), nullable=True),
            sa.Column('finding_fingerprint', sa.String(length=64), nullable=True, index=True),
            sa.Column('risk_delta', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='RECORDED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 18. regression_decisions
    if 'regression_decisions' not in existing_tables:
        op.create_table(
            'regression_decisions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('event_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('decision', sa.String(length=32), nullable=False, index=True),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='ACTIVE', index=True),
            sa.Column('notes', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table('regression_decisions')
    op.drop_table('security_timeline_events')
    op.drop_table('change_impact_records')
    op.drop_table('differential_scan_runs')
    op.drop_table('evidence_freshness_records')
    op.drop_table('identity_drift_events')
    op.drop_table('workflow_regression_events')
    op.drop_table('security_control_states')
    op.drop_table('risk_regression_events')
    op.drop_table('finding_lifecycle_events')
    op.drop_table('api_drift_events')
    op.drop_table('endpoint_drift_events')
    op.drop_table('security_deltas')
    op.drop_table('temporal_security_events')
    op.drop_table('security_baseline_findings')
    op.drop_table('security_baseline_assets')
    op.drop_table('security_baselines')

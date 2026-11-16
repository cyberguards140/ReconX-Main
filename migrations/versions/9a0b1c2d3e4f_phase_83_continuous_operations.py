"""Phase 83: Continuous Security Operations, Event-Driven Assessment & Intelligent Reassessment Engine (CSOE & IRDE).

Revision ID: 9a0b1c2d3e4f
Revises: 8f9a0b1c2d3e
Create Date: 2026-09-14 19:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '9a0b1c2d3e4f'
down_revision = '8f9a0b1c2d3e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    is_postgres = bind.dialect.name == 'postgresql'

    # 1. security_events
    if 'security_events' not in existing_tables:
        op.create_table(
            'security_events',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('event_type', sa.String(64), nullable=False, index=True),
            sa.Column('category', sa.String(32), nullable=False, index=True, server_default='CHANGE'),
            sa.Column('source', sa.String(32), nullable=False, index=True, server_default='INTERNAL_SCAN'),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('event_fingerprint', sa.String(64), nullable=False, unique=True, index=True),
            sa.Column('idempotency_key', sa.String(128), nullable=True, index=True),
            sa.Column('correlation_id', sa.String(64), nullable=True, index=True),
            sa.Column('scope_context_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('source_timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('received_at', sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
            sa.Column('schema_version', sa.String(32), nullable=False, server_default='v3.3.0'),
        )

    # 2. event_processing_records
    if 'event_processing_records' not in existing_tables:
        op.create_table(
            'event_processing_records',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('event_id', sa.String(64), sa.ForeignKey('security_events.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('state', sa.String(32), nullable=False, index=True, server_default='RECEIVED'),
            sa.Column('previous_state', sa.String(32), nullable=True),
            sa.Column('actor', sa.String(64), nullable=False, server_default='system'),
            sa.Column('rationale', sa.Text(), nullable=True),
            sa.Column('execution_duration_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('transitioned_at', sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
        )

    # 3. event_correlations
    if 'event_correlations' not in existing_tables:
        op.create_table(
            'event_correlations',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('cluster_type', sa.String(64), nullable=False, server_default='DEPLOYMENT_CHANGE_CLUSTER'),
            sa.Column('event_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('lead_event_id', sa.String(64), nullable=True),
            sa.Column('window_start', sa.DateTime(timezone=True), nullable=False),
            sa.Column('window_end', sa.DateTime(timezone=True), nullable=False),
            sa.Column('summary', sa.Text(), nullable=False, server_default=''),
        )

    # 4. event_decisions
    if 'event_decisions' not in existing_tables:
        op.create_table(
            'event_decisions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('event_id', sa.String(64), sa.ForeignKey('security_events.id', ondelete='CASCADE'), nullable=False, unique=True, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('decision', sa.String(32), nullable=False, index=True, server_default='NO_ACTION'),
            sa.Column('profile', sa.String(32), nullable=False, index=True, server_default='MINIMAL'),
            sa.Column('priority', sa.String(16), nullable=False, index=True, server_default='P3'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('relevance', sa.String(32), nullable=False, server_default='LOW'),
            sa.Column('reasons_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('affected_entities_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('recommended_action', sa.String(64), nullable=False, server_default='MONITOR'),
            sa.Column('decided_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. reassessment_requests
    if 'reassessment_requests' not in existing_tables:
        op.create_table(
            'reassessment_requests',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('decision_id', sa.String(64), sa.ForeignKey('event_decisions.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('event_id', sa.String(64), sa.ForeignKey('security_events.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('objective', sa.String(128), nullable=False, server_default='Validate security impact'),
            sa.Column('profile', sa.String(32), nullable=False, server_default='MINIMAL'),
            sa.Column('priority', sa.String(16), nullable=False, server_default='P3'),
            sa.Column('scope_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('budget_requests', sa.Integer(), nullable=False, server_default='100'),
            sa.Column('budget_time_seconds', sa.Float(), nullable=False, server_default='300.0'),
            sa.Column('budget_concurrency', sa.Integer(), nullable=False, server_default='2'),
            sa.Column('policy_status', sa.String(32), nullable=False, server_default='PERMITTED'),
            sa.Column('policy_reason', sa.Text(), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='PENDING'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. reassessment_runs
    if 'reassessment_runs' not in existing_tables:
        op.create_table(
            'reassessment_runs',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('request_id', sa.String(64), sa.ForeignKey('reassessment_requests.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('orchestrator_job_id', sa.String(64), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, index=True, server_default='RUNNING'),
            sa.Column('requests_consumed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('time_consumed_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('findings_discovered_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('findings_validated_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('regressions_confirmed_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('pre_posture_score', sa.Float(), nullable=True),
            sa.Column('post_posture_score', sa.Float(), nullable=True),
            sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        )

    # 7. event_suppressions
    if 'event_suppressions' not in existing_tables:
        op.create_table(
            'event_suppressions',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('event_type_pattern', sa.String(128), nullable=False),
            sa.Column('entity_pattern', sa.String(256), nullable=True),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('owner', sa.String(64), nullable=False, server_default='security_lead'),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. event_dead_letters
    if 'event_dead_letters' not in existing_tables:
        op.create_table(
            'event_dead_letters',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('event_id', sa.String(64), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('payload_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('failure_reason', sa.Text(), nullable=False),
            sa.Column('attempt_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('resolved', sa.Boolean(), nullable=False, server_default=sa.text('0' if not is_postgres else 'false')),
            sa.Column('resolved_by', sa.String(64), nullable=True),
        )

    # 9. continuous_snapshots
    if 'continuous_snapshots' not in existing_tables:
        op.create_table(
            'continuous_snapshots',
            sa.Column('id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('events_processed_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('reassessments_triggered_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('queue_depth', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('active_workers', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('current_posture_score', sa.Float(), nullable=False, server_default='100.0'),
            sa.Column('current_posture_state', sa.String(32), nullable=False, server_default='ASSESSED'),
            sa.Column('captured_at', sa.DateTime(timezone=True), nullable=False, index=True, server_default=sa.func.now()),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Drop in reverse dependency order
    tables_to_drop = [
        'continuous_snapshots',
        'event_dead_letters',
        'event_suppressions',
        'reassessment_runs',
        'reassessment_requests',
        'event_decisions',
        'event_correlations',
        'event_processing_records',
        'security_events',
    ]

    for table in tables_to_drop:
        if table in existing_tables:
            op.drop_table(table)

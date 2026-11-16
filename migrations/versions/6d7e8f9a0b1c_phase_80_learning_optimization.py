"""Phase 80: Autonomous Security Validation Learning, Policy Optimization & Investigation Memory Engine (HLOE).

Revision ID: 6d7e8f9a0b1c
Revises: 5c6d7e8f9a0b
Create Date: 2026-09-14 16:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '6d7e8f9a0b1c'
down_revision = '5c6d7e8f9a0b'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Determine JSON type based on dialect
    is_postgres = bind.dialect.name == 'postgresql'
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_postgres else sa.JSON()

    # 1. hloe_strategies
    if 'hloe_strategies' not in existing_tables:
        op.create_table(
            'hloe_strategies',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('name', sa.String(255), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('category', sa.String(64), nullable=False, index=True),
            sa.Column('test_type', sa.String(64), nullable=False, index=True),
            sa.Column('target_endpoint_classes', json_type, nullable=False),
            sa.Column('prerequisite_features', json_type, nullable=False),
            sa.Column('default_request_cost', sa.Integer(), nullable=False, server_default='5'),
            sa.Column('default_time_cost', sa.Float(), nullable=False, server_default='2.0'),
            sa.Column('default_risk_cost', sa.Float(), nullable=False, server_default='0.1'),
            sa.Column('lifecycle_state', sa.String(32), nullable=False, index=True, server_default='DISCOVERED'),
            sa.Column('lifecycle_reason', sa.Text(), nullable=True),
            sa.Column('fingerprint_hash', sa.String(64), nullable=False, index=True),
            sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('is_frozen', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('health', sa.String(32), nullable=False, server_default='INSUFFICIENT_DATA'),
            sa.Column('project_id', sa.String(64), nullable=False, index=True, server_default='default-project'),
            sa.Column('organization_id', sa.String(64), nullable=True, index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. hloe_strategy_versions
    if 'hloe_strategy_versions' not in existing_tables:
        op.create_table(
            'hloe_strategy_versions',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('strategy_id', sa.String(36), sa.ForeignKey('hloe_strategies.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('version_number', sa.Integer(), nullable=False),
            sa.Column('definition_snapshot', json_type, nullable=False),
            sa.Column('changelog', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. hloe_learning_events
    if 'hloe_learning_events' not in existing_tables:
        op.create_table(
            'hloe_learning_events',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('organization_id', sa.String(64), nullable=True, index=True),
            sa.Column('strategy_id', sa.String(36), sa.ForeignKey('hloe_strategies.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('investigation_id', sa.String(64), nullable=True, index=True),
            sa.Column('validation_id', sa.String(64), nullable=True, index=True),
            sa.Column('candidate_id', sa.String(64), nullable=True, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('outcome', sa.String(32), nullable=False, index=True),
            sa.Column('context_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('context_data', json_type, nullable=False),
            sa.Column('requests_sent', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('execution_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('evidence_types', json_type, nullable=False),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('sanitized_evidence_summary', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. hloe_strategy_statistics
    if 'hloe_strategy_statistics' not in existing_tables:
        op.create_table(
            'hloe_strategy_statistics',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('strategy_id', sa.String(36), sa.ForeignKey('hloe_strategies.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('context_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('total_attempts', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('verified_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('rejected_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('inconclusive_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('blocked_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('bayesian_alpha', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('bayesian_beta', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('wilson_lower_bound', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('avg_requests', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('avg_latency_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('rate_limit_hits', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('health', sa.String(32), nullable=False, server_default='INSUFFICIENT_DATA'),
            sa.Column('last_outcome', sa.String(32), nullable=True),
            sa.Column('last_event_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. hloe_context_memories
    if 'hloe_context_memories' not in existing_tables:
        op.create_table(
            'hloe_context_memories',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('strategy_id', sa.String(36), sa.ForeignKey('hloe_strategies.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('context_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('app_framework', sa.String(64), nullable=False, server_default='generic'),
            sa.Column('endpoint_class', sa.String(64), nullable=False, server_default='data_api'),
            sa.Column('param_class', sa.String(64), nullable=False, server_default='identifier'),
            sa.Column('auth_context', sa.String(64), nullable=False, server_default='authenticated'),
            sa.Column('yield_rate', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('attempts', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. hloe_false_positive_patterns
    if 'hloe_false_positive_patterns' not in existing_tables:
        op.create_table(
            'hloe_false_positive_patterns',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('pattern_name', sa.String(255), nullable=False),
            sa.Column('pattern_signature', sa.String(64), nullable=False, index=True),
            sa.Column('context_constraints', json_type, nullable=False),
            sa.Column('match_regex', sa.Text(), nullable=True),
            sa.Column('rejection_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('verified_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('reliability_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('is_suppressed', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('ttl_seconds', sa.Integer(), nullable=False, server_default='2592000'),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True, index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. hloe_positive_patterns
    if 'hloe_positive_patterns' not in existing_tables:
        op.create_table(
            'hloe_positive_patterns',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('strategy_id', sa.String(36), sa.ForeignKey('hloe_strategies.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('pattern_signature', sa.String(64), nullable=False, index=True),
            sa.Column('parameter_archetype', sa.String(128), nullable=True),
            sa.Column('endpoint_class', sa.String(128), nullable=True),
            sa.Column('verified_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('historical_yield_rate', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('priority_boost', sa.Float(), nullable=False, server_default='1.5'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. hloe_analyst_feedback
    if 'hloe_analyst_feedback' not in existing_tables:
        op.create_table(
            'hloe_analyst_feedback',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('finding_id', sa.String(64), nullable=False, index=True),
            sa.Column('strategy_id', sa.String(36), sa.ForeignKey('hloe_strategies.id', ondelete='CASCADE'), nullable=True),
            sa.Column('reviewer_id', sa.String(64), nullable=False),
            sa.Column('action', sa.String(32), nullable=False),
            sa.Column('reason', sa.Text(), nullable=True),
            sa.Column('horizon_original_decision', sa.String(32), nullable=True),
            sa.Column('confidence_weight', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('is_validated', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('contradiction_detected', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. hloe_learning_snapshots
    if 'hloe_learning_snapshots' not in existing_tables:
        op.create_table(
            'hloe_learning_snapshots',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('version', sa.Integer(), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('total_strategies', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('total_events', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('strategy_state_blob', json_type, nullable=False),
            sa.Column('sha256_checksum', sa.String(64), nullable=False),
            sa.Column('created_by', sa.String(64), nullable=False, server_default='system'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 10. hloe_learning_audit_logs
    if 'hloe_learning_audit_logs' not in existing_tables:
        op.create_table(
            'hloe_learning_audit_logs',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('action', sa.String(64), nullable=False),
            sa.Column('actor', sa.String(64), nullable=False),
            sa.Column('details', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    # Drop tables in reverse topological order
    op.drop_table('hloe_learning_audit_logs', if_exists=True)
    op.drop_table('hloe_learning_snapshots', if_exists=True)
    op.drop_table('hloe_analyst_feedback', if_exists=True)
    op.drop_table('hloe_positive_patterns', if_exists=True)
    op.drop_table('hloe_false_positive_patterns', if_exists=True)
    op.drop_table('hloe_context_memories', if_exists=True)
    op.drop_table('hloe_strategy_statistics', if_exists=True)
    op.drop_table('hloe_learning_events', if_exists=True)
    op.drop_table('hloe_strategy_versions', if_exists=True)
    op.drop_table('hloe_strategies', if_exists=True)

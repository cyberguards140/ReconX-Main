"""Phase 79: Security Validation Intelligence, Differential Verification & False-Positive Elimination Engine (HVIE).

Revision ID: 5c6d7e8f9a0b
Revises: 4b5c6d7e8f9a
Create Date: 2026-09-14 14:00:00.000000

"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '5c6d7e8f9a0b'
down_revision = '4b5c6d7e8f9a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # Determine JSON type based on dialect
    is_postgres = bind.dialect.name == 'postgresql'
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_postgres else sa.JSON()

    # 1. hvie_validation_runs
    if 'hvie_validation_runs' not in existing_tables:
        op.create_table(
            'hvie_validation_runs',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(64), nullable=False, index=True),
            sa.Column('candidate_id', sa.String(64), nullable=False, index=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('endpoint_id', sa.String(64), nullable=False, index=True),
            sa.Column('auth_context_id', sa.String(64), nullable=False, index=True),
            sa.Column('test_type', sa.String(64), nullable=False),
            sa.Column('profile_type', sa.String(32), nullable=False, server_default='STANDARD'),
            sa.Column('current_state', sa.String(32), nullable=False, index=True, server_default='CANDIDATE'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('fp_likelihood', sa.String(16), nullable=False, server_default='MEDIUM'),
            sa.Column('reproducibility_score', sa.String(16), nullable=False, server_default='UNKNOWN'),
            sa.Column('final_decision', sa.String(32), nullable=False, server_default='PENDING'),
            sa.Column('is_contradictory', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('budget_max_requests', sa.Integer(), nullable=False, server_default='20'),
            sa.Column('budget_requests_used', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('decision_summary', sa.Text(), nullable=True),
            sa.Column('metadata_json', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 2. hvie_validation_attempts
    if 'hvie_validation_attempts' not in existing_tables:
        op.create_table(
            'hvie_validation_attempts',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('validation_id', sa.String(36), sa.ForeignKey('hvie_validation_runs.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('attempt_number', sa.Integer(), nullable=False),
            sa.Column('is_baseline_check', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('request_method', sa.String(16), nullable=False),
            sa.Column('request_url', sa.String(2048), nullable=False),
            sa.Column('request_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('status_code', sa.Integer(), nullable=False),
            sa.Column('response_time_ms', sa.Float(), nullable=False),
            sa.Column('response_fingerprint', sa.String(64), nullable=False, index=True),
            sa.Column('headers_json', json_type, nullable=False),
            sa.Column('normalized_body_hash', sa.String(64), nullable=False),
            sa.Column('error_message', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 3. hvie_validation_baselines
    if 'hvie_validation_baselines' not in existing_tables:
        op.create_table(
            'hvie_validation_baselines',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('target_id', sa.String(64), nullable=False, index=True),
            sa.Column('endpoint_id', sa.String(64), nullable=False, index=True),
            sa.Column('auth_context_id', sa.String(64), nullable=False, index=True),
            sa.Column('status_code', sa.Integer(), nullable=False),
            sa.Column('headers_json', json_type, nullable=False),
            sa.Column('cookies_json', json_type, nullable=False),
            sa.Column('redirect_chain', json_type, nullable=False),
            sa.Column('raw_body_length', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('body_structure_hash', sa.String(64), nullable=False),
            sa.Column('normalized_body_hash', sa.String(64), nullable=False),
            sa.Column('semantic_fields', json_type, nullable=False),
            sa.Column('timing_mean_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('timing_std_dev_ms', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('sample_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 4. hvie_response_comparisons
    if 'hvie_response_comparisons' not in existing_tables:
        op.create_table(
            'hvie_response_comparisons',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('validation_id', sa.String(36), sa.ForeignKey('hvie_validation_runs.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('attempt_id', sa.String(36), sa.ForeignKey('hvie_validation_attempts.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('baseline_id', sa.String(36), sa.ForeignKey('hvie_validation_baselines.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('status_match', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('header_similarity', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('cookie_diff_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('redirect_identical', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('body_ast_similarity', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('semantic_delta', json_type, nullable=False),
            sa.Column('timing_deviation_std_devs', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('overall_similarity', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('behavior_classification', sa.String(32), nullable=False, server_default='EXPECTED'),
            sa.Column('is_security_relevant', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('noise_indicators', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 5. hvie_validation_decisions
    if 'hvie_validation_decisions' not in existing_tables:
        op.create_table(
            'hvie_validation_decisions',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('validation_id', sa.String(36), sa.ForeignKey('hvie_validation_runs.id', ondelete='CASCADE'), nullable=False, unique=True),
            sa.Column('decision', sa.String(32), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False),
            sa.Column('fp_likelihood', sa.String(16), nullable=False),
            sa.Column('reproducibility', sa.String(16), nullable=False),
            sa.Column('is_confirmed', sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column('rules_applied', json_type, nullable=False),
            sa.Column('explanation', sa.Text(), nullable=False),
            sa.Column('decided_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 6. hvie_confidence_history
    if 'hvie_confidence_history' not in existing_tables:
        op.create_table(
            'hvie_confidence_history',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('validation_id', sa.String(36), sa.ForeignKey('hvie_validation_runs.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('stage_name', sa.String(64), nullable=False),
            sa.Column('previous_confidence', sa.Float(), nullable=False),
            sa.Column('new_confidence', sa.Float(), nullable=False),
            sa.Column('delta', sa.Float(), nullable=False),
            sa.Column('reason', sa.String(255), nullable=False),
            sa.Column('recorded_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 7. hvie_validation_profiles
    if 'hvie_validation_profiles' not in existing_tables:
        op.create_table(
            'hvie_validation_profiles',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('name', sa.String(64), nullable=False, unique=True),
            sa.Column('profile_type', sa.String(32), nullable=False),
            sa.Column('repetition_count', sa.Integer(), nullable=False, server_default='3'),
            sa.Column('max_requests', sa.Integer(), nullable=False, server_default='20'),
            sa.Column('timeout_seconds', sa.Integer(), nullable=False, server_default='120'),
            sa.Column('enable_timing_analysis', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('enable_multi_auth_checks', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('custom_rules_json', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 8. hvie_verification_artifacts
    if 'hvie_verification_artifacts' not in existing_tables:
        op.create_table(
            'hvie_verification_artifacts',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('validation_id', sa.String(36), sa.ForeignKey('hvie_validation_runs.id', ondelete='CASCADE'), nullable=False, index=True),
            sa.Column('artifact_type', sa.String(32), nullable=False),
            sa.Column('content_hash', sa.String(64), nullable=False, index=True),
            sa.Column('is_redacted', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('payload_json', json_type, nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 9. hvie_normalization_rules
    if 'hvie_normalization_rules' not in existing_tables:
        op.create_table(
            'hvie_normalization_rules',
            sa.Column('id', sa.String(36), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False, index=True, server_default='default-project'),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('normalization_type', sa.String(32), nullable=False),
            sa.Column('pattern', sa.String(512), nullable=False),
            sa.Column('replacement', sa.String(128), nullable=False),
            sa.Column('target_scope', sa.String(16), nullable=False, server_default='ALL'),
            sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )


def downgrade() -> None:
    # Drop tables in reverse topological order
    op.drop_table('hvie_normalization_rules', if_exists=True)
    op.drop_table('hvie_verification_artifacts', if_exists=True)
    op.drop_table('hvie_validation_profiles', if_exists=True)
    op.drop_table('hvie_confidence_history', if_exists=True)
    op.drop_table('hvie_validation_decisions', if_exists=True)
    op.drop_table('hvie_response_comparisons', if_exists=True)
    op.drop_table('hvie_validation_baselines', if_exists=True)
    op.drop_table('hvie_validation_attempts', if_exists=True)
    op.drop_table('hvie_validation_runs', if_exists=True)

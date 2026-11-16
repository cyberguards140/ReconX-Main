"""Phase 76: Autonomous Security Reasoning, Finding Correlation & Investigation Intelligence Engine Migration.

Revision ID: 2a3b4c5d6e7f
Revises: 1f2a3b4c5d6e
Create Date: 2026-09-14 11:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2a3b4c5d6e7f'
down_revision = '1f2a3b4c5d6e'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. reasoning_observations
    if 'reasoning_observations' not in existing_tables:
        op.create_table(
            'reasoning_observations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('observation_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('obs_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('target', sa.String(length=2048), nullable=False),
            sa.Column('source', sa.String(length=64), nullable=False, index=True),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('attributes_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('scope_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('authentication_context', sa.String(length=64), nullable=True, index=True),
            sa.Column('deduplication_key', sa.String(length=256), nullable=False, index=True),
            sa.Column('sensitivity', sa.String(length=32), nullable=False, server_default='INTERNAL'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. reasoning_signals
    if 'reasoning_signals' not in existing_tables:
        op.create_table(
            'reasoning_signals',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('signal_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('signal_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('strength', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('attributes_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. reasoning_hypotheses
    if 'reasoning_hypotheses' not in existing_tables:
        op.create_table(
            'reasoning_hypotheses',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('hypothesis_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('category', sa.String(length=64), nullable=False, index=True),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='OPEN', index=True),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('confidence_tier', sa.String(length=32), nullable=False, server_default='LOW'),
            sa.Column('hypothesis_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. reasoning_investigations
    if 'reasoning_investigations' not in existing_tables:
        op.create_table(
            'reasoning_investigations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('investigation_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('hypothesis_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('priority', sa.String(length=64), nullable=False, server_default='MEDIUM INVESTIGATION', index=True),
            sa.Column('state', sa.String(length=32), nullable=False, server_default='QUEUED', index=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 5. reasoning_investigation_steps
    if 'reasoning_investigation_steps' not in existing_tables:
        op.create_table(
            'reasoning_investigation_steps',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('investigation_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('step_index', sa.Integer(), nullable=False),
            sa.Column('action', sa.String(length=64), nullable=False),
            sa.Column('target_endpoint', sa.String(length=2048), nullable=False),
            sa.Column('method', sa.String(length=16), nullable=False, server_default='GET'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='not tested'),
            sa.Column('result_evidence_id', sa.String(length=128), nullable=True),
            sa.Column('error_message', sa.Text(), nullable=True),
        )

    # 6. reasoning_finding_correlations
    if 'reasoning_finding_correlations' not in existing_tables:
        op.create_table(
            'reasoning_finding_correlations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('correlation_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('hypothesis_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('root_cause_id', sa.String(length=128), nullable=True, index=True),
            sa.Column('lifecycle_status', sa.String(length=32), nullable=False, server_default='CANDIDATE', index=True),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 7. reasoning_finding_roots
    if 'reasoning_finding_roots' not in existing_tables:
        op.create_table(
            'reasoning_finding_roots',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('root_cause_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('title', sa.String(length=256), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('vulnerability_family', sa.String(length=64), nullable=False, server_default='GENERAL'),
            sa.Column('remediation_guidance', sa.Text(), nullable=False, server_default=''),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 8. reasoning_review_actions
    if 'reasoning_review_actions' not in existing_tables:
        op.create_table(
            'reasoning_review_actions',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('event_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('target_entity_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('action', sa.String(length=64), nullable=False),
            sa.Column('reviewer_id', sa.String(length=64), nullable=False),
            sa.Column('notes', sa.Text(), nullable=False, server_default=''),
            sa.Column('audit_hash', sa.String(length=64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 9. reasoning_ai_runs
    if 'reasoning_ai_runs' not in existing_tables:
        op.create_table(
            'reasoning_ai_runs',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=64), nullable=False, index=True),
            sa.Column('tenant_id', sa.String(length=64), nullable=False, server_default='default-tenant', index=True),
            sa.Column('run_id', sa.String(length=128), nullable=False, index=True),
            sa.Column('model', sa.String(length=64), nullable=False),
            sa.Column('prompt_version', sa.String(length=32), nullable=False),
            sa.Column('generated_by', sa.String(length=64), nullable=False, server_default='HORIZON_AI_ASSISTANT'),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('validation_status', sa.String(length=32), nullable=False, server_default='VALIDATED'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'reasoning_ai_runs',
        'reasoning_review_actions',
        'reasoning_finding_roots',
        'reasoning_finding_correlations',
        'reasoning_investigation_steps',
        'reasoning_investigations',
        'reasoning_hypotheses',
        'reasoning_signals',
        'reasoning_observations',
    ]

    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

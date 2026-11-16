"""Phase 47: Cross-Case Security Assurance Synthesis & Posture Reasoning

Revision ID: a4b5c6d7e8f9
Revises: z3a4b5c6d7e8
Create Date: 2026-09-12 21:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a4b5c6d7e8f9'
down_revision = 'z3a4b5c6d7e8'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. security_syntheses
    op.create_table(
        'security_syntheses',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('synthesis_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('program_id', sa.String(length=64), nullable=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False, server_default=''),
        sa.Column('objective', sa.Text(), nullable=False, server_default=''),
        sa.Column('synthesis_type', sa.String(length=64), nullable=False, server_default='SECURITY_OBJECTIVE'),
        sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
        sa.Column('versions', sa.String(length=128), nullable=False, server_default='1.0.0'),
        sa.Column('authorization_reference', sa.String(length=128), nullable=False, server_default='AUTHORIZED'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='DRAFT'),
        sa.Column('conclusion', sa.String(length=32), nullable=False, server_default='INCONCLUSIVE'),
        sa.Column('support_level', sa.String(length=32), nullable=False, server_default='NONE'),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('case_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('claim_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('evidence_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assurance_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('supporting_cases_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('contradicting_cases_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('dependencies_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('coverage_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('gaps_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('unknowns_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('freshness_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('owner', sa.String(length=128), nullable=False, server_default='system'),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_security_syntheses_synthesis_id', 'security_syntheses', ['synthesis_id'], unique=True)
    op.create_index('ix_security_syntheses_organization_id', 'security_syntheses', ['organization_id'])
    op.create_index('ix_security_syntheses_project_id', 'security_syntheses', ['project_id'])
    op.create_index('ix_security_syntheses_name', 'security_syntheses', ['name'])
    op.create_index('ix_security_syntheses_synthesis_type', 'security_syntheses', ['synthesis_type'])
    op.create_index('ix_security_syntheses_status', 'security_syntheses', ['status'])
    op.create_index('ix_security_syntheses_conclusion', 'security_syntheses', ['conclusion'])

    # 2. security_synthesis_cases
    op.create_table(
        'security_synthesis_cases',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('synthesis_id', sa.String(length=64), nullable=False),
        sa.Column('case_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('necessity', sa.String(length=32), nullable=False, server_default='REQUIRED'),
        sa.Column('applicability_state', sa.String(length=32), nullable=False, server_default='DIRECTLY_APPLICABLE'),
        sa.Column('weight', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('applicability_notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('conditions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_security_synthesis_cases_synthesis_id', 'security_synthesis_cases', ['synthesis_id'])
    op.create_index('ix_security_synthesis_cases_case_id', 'security_synthesis_cases', ['case_id'])
    op.create_index('ix_security_synthesis_cases_organization_id', 'security_synthesis_cases', ['organization_id'])
    op.create_index('ix_security_synthesis_cases_necessity', 'security_synthesis_cases', ['necessity'])
    op.create_index('ix_security_synthesis_cases_applicability_state', 'security_synthesis_cases', ['applicability_state'])

    # 3. security_synthesis_evaluations
    op.create_table(
        'security_synthesis_evaluations',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('evaluation_id', sa.String(length=64), nullable=False),
        sa.Column('synthesis_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('evaluation_version', sa.String(length=32), nullable=False, server_default='v1.0'),
        sa.Column('ruleset_version', sa.String(length=32), nullable=False, server_default='v47.core'),
        sa.Column('conclusion', sa.String(length=32), nullable=False),
        sa.Column('support_level', sa.String(length=32), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('step_audit_trail_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('case_evaluation_summary_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('contradictions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('coverage_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('gaps_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('unknowns_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('independence_breakdown_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('freshness_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('explanation_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('recommended_actions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('evaluated_by', sa.String(length=128), nullable=False, server_default='system'),
        sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_security_synthesis_evaluations_evaluation_id', 'security_synthesis_evaluations', ['evaluation_id'], unique=True)
    op.create_index('ix_security_synthesis_evaluations_synthesis_id', 'security_synthesis_evaluations', ['synthesis_id'])
    op.create_index('ix_security_synthesis_evaluations_organization_id', 'security_synthesis_evaluations', ['organization_id'])
    op.create_index('ix_security_synthesis_evaluations_conclusion', 'security_synthesis_evaluations', ['conclusion'])

    # 4. security_synthesis_gaps
    op.create_table(
        'security_synthesis_gaps',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('gap_id', sa.String(length=64), nullable=False),
        sa.Column('synthesis_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('gap_type', sa.String(length=64), nullable=False),
        sa.Column('target_dimension', sa.String(length=64), nullable=False, server_default='SCOPE'),
        sa.Column('description', sa.Text(), nullable=False, server_default=''),
        sa.Column('impact_on_synthesis', sa.String(length=64), nullable=False, server_default='MEDIUM'),
        sa.Column('remediation_guidance', sa.Text(), nullable=False, server_default=''),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='OPEN'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_security_synthesis_gaps_gap_id', 'security_synthesis_gaps', ['gap_id'], unique=True)
    op.create_index('ix_security_synthesis_gaps_synthesis_id', 'security_synthesis_gaps', ['synthesis_id'])
    op.create_index('ix_security_synthesis_gaps_organization_id', 'security_synthesis_gaps', ['organization_id'])
    op.create_index('ix_security_synthesis_gaps_gap_type', 'security_synthesis_gaps', ['gap_type'])
    op.create_index('ix_security_synthesis_gaps_status', 'security_synthesis_gaps', ['status'])

    # 5. security_synthesis_reviews
    op.create_table(
        'security_synthesis_reviews',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('review_id', sa.String(length=64), nullable=False),
        sa.Column('synthesis_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('reviewer', sa.String(length=128), nullable=False),
        sa.Column('action', sa.String(length=64), nullable=False),
        sa.Column('previous_status', sa.String(length=32), nullable=False, server_default='DRAFT'),
        sa.Column('new_status', sa.String(length=32), nullable=False, server_default='REVIEW_REQUIRED'),
        sa.Column('notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('is_automated', sa.Boolean(), nullable=False, server_default=sa.text('0')),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_security_synthesis_reviews_review_id', 'security_synthesis_reviews', ['review_id'], unique=True)
    op.create_index('ix_security_synthesis_reviews_synthesis_id', 'security_synthesis_reviews', ['synthesis_id'])
    op.create_index('ix_security_synthesis_reviews_organization_id', 'security_synthesis_reviews', ['organization_id'])
    op.create_index('ix_security_synthesis_reviews_action', 'security_synthesis_reviews', ['action'])

    # 6. security_synthesis_snapshots
    op.create_table(
        'security_synthesis_snapshots',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('snapshot_id', sa.String(length=64), nullable=False),
        sa.Column('synthesis_id', sa.String(length=64), nullable=True),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('program_id', sa.String(length=64), nullable=True),
        sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
        sa.Column('version', sa.String(length=64), nullable=False, server_default='1.0.0'),
        sa.Column('as_of', sa.DateTime(timezone=True), nullable=False),
        sa.Column('source_syntheses_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('objective_states_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('supported_cases_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('contradicting_cases_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('coverage_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('gaps_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('unknowns_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('freshness_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('assurance_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_security_synthesis_snapshots_snapshot_id', 'security_synthesis_snapshots', ['snapshot_id'], unique=True)
    op.create_index('ix_security_synthesis_snapshots_synthesis_id', 'security_synthesis_snapshots', ['synthesis_id'])
    op.create_index('ix_security_synthesis_snapshots_organization_id', 'security_synthesis_snapshots', ['organization_id'])
    op.create_index('ix_security_synthesis_snapshots_project_id', 'security_synthesis_snapshots', ['project_id'])


def downgrade() -> None:
    op.drop_table('security_synthesis_snapshots')
    op.drop_table('security_synthesis_reviews')
    op.drop_table('security_synthesis_gaps')
    op.drop_table('security_synthesis_evaluations')
    op.drop_table('security_synthesis_cases')
    op.drop_table('security_syntheses')

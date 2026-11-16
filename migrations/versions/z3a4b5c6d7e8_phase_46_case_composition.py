"""Phase 46: Security Assurance Composition, Multi-Claim Reasoning & Security Case Synthesis

Revision ID: z3a4b5c6d7e8
Revises: y2a3b4c5d6e7
Create Date: 2026-09-12 20:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'z3a4b5c6d7e8'
down_revision = 'y2a3b4c5d6e7'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Extend security_cases with Phase 46 fields
    with op.batch_alter_table('security_cases') as batch_op:
        batch_op.alter_column('project_id', existing_type=sa.String(length=36), nullable=True)
        batch_op.add_column(sa.Column('case_id', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'))
        batch_op.add_column(sa.Column('program_id', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('name', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('objective', sa.Text(), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('case_type', sa.String(length=64), nullable=False, server_default='SECURITY_OBJECTIVE'))
        batch_op.add_column(sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'))
        batch_op.add_column(sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'))
        batch_op.add_column(sa.Column('version', sa.String(length=64), nullable=False, server_default='1.0.0'))
        batch_op.add_column(sa.Column('authorization_reference', sa.String(length=128), nullable=False, server_default='AUTHORIZED'))
        batch_op.add_column(sa.Column('conclusion', sa.String(length=32), nullable=False, server_default='INCONCLUSIVE'))
        batch_op.add_column(sa.Column('support_level', sa.String(length=32), nullable=False, server_default='NONE'))
        batch_op.add_column(sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'))
        batch_op.add_column(sa.Column('owner', sa.String(length=128), nullable=False, server_default='system'))
        batch_op.add_column(sa.Column('claim_references_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('evidence_references_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('proof_references_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('supporting_arguments_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('contradicting_arguments_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('unknowns_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('coverage_json', sa.Text(), nullable=False, server_default='{}'))
        batch_op.add_column(sa.Column('gaps_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('dependencies_json', sa.Text(), nullable=False, server_default='[]'))
        batch_op.add_column(sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'))
        batch_op.create_index('ix_security_cases_case_id', ['case_id'], unique=True)
        batch_op.create_index('ix_security_cases_organization_id', ['organization_id'])
        batch_op.create_index('ix_security_cases_case_type', ['case_type'])
        batch_op.create_index('ix_security_cases_conclusion', ['conclusion'])

    # 2. security_case_claims
    op.create_table(
        'security_case_claims',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('case_id', sa.String(length=64), nullable=False),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('necessity', sa.String(length=32), nullable=False, server_default='REQUIRED'),
        sa.Column('status_at_addition', sa.String(length=32), nullable=False, server_default='PROPOSED'),
        sa.Column('weight', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_case_claims_case_id', 'security_case_claims', ['case_id'])
    op.create_index('ix_security_case_claims_claim_id', 'security_case_claims', ['claim_id'])
    op.create_index('ix_security_case_claims_organization_id', 'security_case_claims', ['organization_id'])
    op.create_index('ix_security_case_claims_necessity', 'security_case_claims', ['necessity'])

    # 3. security_case_arguments
    op.create_table(
        'security_case_arguments',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('argument_id', sa.String(length=64), nullable=False),
        sa.Column('case_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('claim_id', sa.String(length=64), nullable=True),
        sa.Column('premises_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('supporting_evidence_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('supporting_claims_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('counter_evidence_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('counter_claims_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('conditions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('reasoning_method', sa.String(length=64), nullable=False, server_default='DEDUCTIVE'),
        sa.Column('conclusion', sa.String(length=64), nullable=False, server_default='SUPPORTED'),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_case_arguments_argument_id', 'security_case_arguments', ['argument_id'], unique=True)
    op.create_index('ix_security_case_arguments_case_id', 'security_case_arguments', ['case_id'])
    op.create_index('ix_security_case_arguments_organization_id', 'security_case_arguments', ['organization_id'])
    op.create_index('ix_security_case_arguments_claim_id', 'security_case_arguments', ['claim_id'])

    # 4. security_case_evaluations
    op.create_table(
        'security_case_evaluations',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('evaluation_id', sa.String(length=64), nullable=False),
        sa.Column('case_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('evaluation_version', sa.String(length=32), nullable=False, server_default='v1.0'),
        sa.Column('ruleset_version', sa.String(length=32), nullable=False, server_default='v46.core'),
        sa.Column('conclusion', sa.String(length=32), nullable=False),
        sa.Column('support_level', sa.String(length=32), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('required_claim_status_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('supporting_claims_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('contradicting_claims_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('coverage_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('gaps_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('independence_breakdown_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('freshness_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('explainability_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('recommended_next_steps', sa.Text(), nullable=False, server_default=''),
        sa.Column('evaluated_by', sa.String(length=128), nullable=False, server_default='system'),
        sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_case_evaluations_evaluation_id', 'security_case_evaluations', ['evaluation_id'], unique=True)
    op.create_index('ix_security_case_evaluations_case_id', 'security_case_evaluations', ['case_id'])
    op.create_index('ix_security_case_evaluations_organization_id', 'security_case_evaluations', ['organization_id'])
    op.create_index('ix_security_case_evaluations_conclusion', 'security_case_evaluations', ['conclusion'])

    # 5. security_case_gaps
    op.create_table(
        'security_case_gaps',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('gap_id', sa.String(length=64), nullable=False),
        sa.Column('case_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('gap_type', sa.String(length=64), nullable=False),
        sa.Column('target_dimension', sa.String(length=64), nullable=False, server_default='SCOPE'),
        sa.Column('description', sa.Text(), nullable=False, server_default=''),
        sa.Column('impact_on_case', sa.String(length=64), nullable=False, server_default='MEDIUM'),
        sa.Column('remediation_guidance', sa.Text(), nullable=False, server_default=''),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='OPEN'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_case_gaps_gap_id', 'security_case_gaps', ['gap_id'], unique=True)
    op.create_index('ix_security_case_gaps_case_id', 'security_case_gaps', ['case_id'])
    op.create_index('ix_security_case_gaps_organization_id', 'security_case_gaps', ['organization_id'])
    op.create_index('ix_security_case_gaps_gap_type', 'security_case_gaps', ['gap_type'])
    op.create_index('ix_security_case_gaps_status', 'security_case_gaps', ['status'])

    # 6. security_case_reviews
    op.create_table(
        'security_case_reviews',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('review_id', sa.String(length=64), nullable=False),
        sa.Column('case_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('reviewer', sa.String(length=128), nullable=False),
        sa.Column('action', sa.String(length=64), nullable=False),
        sa.Column('previous_status', sa.String(length=32), nullable=False, server_default='DRAFT'),
        sa.Column('new_status', sa.String(length=32), nullable=False, server_default='UNDER_REVIEW'),
        sa.Column('notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_case_reviews_review_id', 'security_case_reviews', ['review_id'], unique=True)
    op.create_index('ix_security_case_reviews_case_id', 'security_case_reviews', ['case_id'])
    op.create_index('ix_security_case_reviews_organization_id', 'security_case_reviews', ['organization_id'])
    op.create_index('ix_security_case_reviews_action', 'security_case_reviews', ['action'])

    # 7. security_case_dependencies
    op.create_table(
        'security_case_dependencies',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('dependency_id', sa.String(length=64), nullable=False),
        sa.Column('parent_case_id', sa.String(length=64), nullable=False),
        sa.Column('child_case_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('dependency_type', sa.String(length=64), nullable=False, server_default='SUBCASE'),
        sa.Column('weight', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_case_dependencies_dependency_id', 'security_case_dependencies', ['dependency_id'], unique=True)
    op.create_index('ix_security_case_dependencies_parent_case_id', 'security_case_dependencies', ['parent_case_id'])
    op.create_index('ix_security_case_dependencies_child_case_id', 'security_case_dependencies', ['child_case_id'])
    op.create_index('ix_security_case_dependencies_organization_id', 'security_case_dependencies', ['organization_id'])


def downgrade() -> None:
    op.drop_table('security_case_dependencies')
    op.drop_table('security_case_reviews')
    op.drop_table('security_case_gaps')
    op.drop_table('security_case_evaluations')
    op.drop_table('security_case_arguments')
    op.drop_table('security_case_claims')
    with op.batch_alter_table('security_cases') as batch_op:
        batch_op.drop_index('ix_security_cases_conclusion')
        batch_op.drop_index('ix_security_cases_case_type')
        batch_op.drop_index('ix_security_cases_organization_id')
        batch_op.drop_index('ix_security_cases_case_id')
        batch_op.drop_column('metadata_json')
        batch_op.drop_column('expires_at')
        batch_op.drop_column('reviewed_at')
        batch_op.drop_column('dependencies_json')
        batch_op.drop_column('gaps_json')
        batch_op.drop_column('coverage_json')
        batch_op.drop_column('unknowns_json')
        batch_op.drop_column('limitations_json')
        batch_op.drop_column('assumptions_json')
        batch_op.drop_column('contradicting_arguments_json')
        batch_op.drop_column('supporting_arguments_json')
        batch_op.drop_column('proof_references_json')
        batch_op.drop_column('evidence_references_json')
        batch_op.drop_column('claim_references_json')
        batch_op.drop_column('owner')
        batch_op.drop_column('confidence')
        batch_op.drop_column('support_level')
        batch_op.drop_column('conclusion')
        batch_op.drop_column('authorization_reference')
        batch_op.drop_column('version')
        batch_op.drop_column('environment')
        batch_op.drop_column('scope')
        batch_op.drop_column('case_type')
        batch_op.drop_column('objective')
        batch_op.drop_column('name')
        batch_op.drop_column('program_id')
        batch_op.drop_column('organization_id')
        batch_op.drop_column('case_id')

"""Phase 45: Security Evidence Synthesis, Claim Correlation & Verifiable Security Conclusions

Revision ID: y2a3b4c5d6e7
Revises: x1f2a3b4c5d6
Create Date: 2026-09-12 19:35:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'y2a3b4c5d6e7'
down_revision = 'x1f2a3b4c5d6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. security_claims
    op.create_table(
        'security_claims',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('program_id', sa.String(length=36), nullable=True),
        sa.Column('claim_type', sa.String(length=64), nullable=False, server_default='BEHAVIORAL'),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('predicate', sa.Text(), nullable=False),
        sa.Column('conditions_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('statement', sa.Text(), nullable=False),
        sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
        sa.Column('version', sa.String(length=64), nullable=True),
        sa.Column('asset_reference', sa.String(length=128), nullable=True),
        sa.Column('endpoint_reference', sa.String(length=255), nullable=True),
        sa.Column('service_reference', sa.String(length=128), nullable=True),
        sa.Column('identity_reference', sa.String(length=128), nullable=True),
        sa.Column('role_reference', sa.String(length=128), nullable=True),
        sa.Column('time_window_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('time_window_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('authorization_reference', sa.String(length=128), nullable=False, server_default='AUTHORIZED'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='PROPOSED'),
        sa.Column('support_level', sa.String(length=32), nullable=False, server_default='NONE'),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
        sa.Column('evidence_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('proof_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('contradiction_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('gap_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('provenance_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('validated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('superseded_by_claim_id', sa.String(length=64), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claims_claim_id', 'security_claims', ['claim_id'], unique=True)
    op.create_index('ix_security_claims_organization_id', 'security_claims', ['organization_id'])
    op.create_index('ix_security_claims_project_id', 'security_claims', ['project_id'])
    op.create_index('ix_security_claims_program_id', 'security_claims', ['program_id'])
    op.create_index('ix_security_claims_claim_type', 'security_claims', ['claim_type'])
    op.create_index('ix_security_claims_subject', 'security_claims', ['subject'])
    op.create_index('ix_security_claims_environment', 'security_claims', ['environment'])
    op.create_index('ix_security_claims_status', 'security_claims', ['status'])
    op.create_index('ix_security_claims_support_level', 'security_claims', ['support_level'])

    # 2. security_claim_evidence_relations
    op.create_table(
        'security_claim_evidence_relations',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('relation_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('evidence_reference_id', sa.String(length=64), nullable=False),
        sa.Column('relation_type', sa.String(length=64), nullable=False, server_default='DIRECTLY_SUPPORTS'),
        sa.Column('independence', sa.String(length=32), nullable=False, server_default='INDEPENDENT'),
        sa.Column('directness', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('relevance', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('freshness_status', sa.String(length=32), nullable=False, server_default='FRESH'),
        sa.Column('applicability_status', sa.String(length=32), nullable=False, server_default='APPLICABLE'),
        sa.Column('integrity_status', sa.String(length=32), nullable=False, server_default='VERIFIED'),
        sa.Column('provenance_quality', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('methodology_quality', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('coverage_scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claim_evidence_relations_relation_id', 'security_claim_evidence_relations', ['relation_id'], unique=True)
    op.create_index('ix_security_claim_evidence_relations_organization_id', 'security_claim_evidence_relations', ['organization_id'])
    op.create_index('ix_security_claim_evidence_relations_claim_id', 'security_claim_evidence_relations', ['claim_id'])
    op.create_index('ix_security_claim_evidence_relations_evidence_ref_id', 'security_claim_evidence_relations', ['evidence_reference_id'])
    op.create_index('ix_security_claim_evidence_relations_relation_type', 'security_claim_evidence_relations', ['relation_type'])
    op.create_index('ix_security_claim_evidence_relations_independence', 'security_claim_evidence_relations', ['independence'])
    op.create_index('ix_security_claim_evidence_relations_freshness_status', 'security_claim_evidence_relations', ['freshness_status'])
    op.create_index('ix_security_claim_evidence_relations_applicability_status', 'security_claim_evidence_relations', ['applicability_status'])
    op.create_index('ix_security_claim_evidence_relations_integrity_status', 'security_claim_evidence_relations', ['integrity_status'])

    # 3. security_claim_evaluations
    op.create_table(
        'security_claim_evaluations',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('evaluation_id', sa.String(length=64), nullable=False),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('evaluation_version', sa.String(length=32), nullable=False, server_default='v1.0'),
        sa.Column('ruleset_version', sa.String(length=32), nullable=False, server_default='v1.0'),
        sa.Column('evaluator_id', sa.String(length=128), nullable=False, server_default='system'),
        sa.Column('support_level', sa.String(length=32), nullable=False, server_default='NONE'),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0.5'),
        sa.Column('conclusion', sa.String(length=32), nullable=False, server_default='INSUFFICIENT_EVIDENCE'),
        sa.Column('supporting_evidence_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('contradicting_evidence_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('contextual_evidence_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('evidence_gaps_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('assumptions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('scope_evaluation_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('explainability_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('lineage_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('recommended_next_step', sa.Text(), nullable=False, server_default=''),
        sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claim_evaluations_evaluation_id', 'security_claim_evaluations', ['evaluation_id'], unique=True)
    op.create_index('ix_security_claim_evaluations_claim_id', 'security_claim_evaluations', ['claim_id'])
    op.create_index('ix_security_claim_evaluations_organization_id', 'security_claim_evaluations', ['organization_id'])
    op.create_index('ix_security_claim_evaluations_support_level', 'security_claim_evaluations', ['support_level'])
    op.create_index('ix_security_claim_evaluations_conclusion', 'security_claim_evaluations', ['conclusion'])

    # 4. security_claim_gaps
    op.create_table(
        'security_claim_gaps',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('gap_id', sa.String(length=64), nullable=False),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('gap_type', sa.String(length=64), nullable=False, server_default='MISSING_SCOPE'),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('severity', sa.String(length=32), nullable=False, server_default='MEDIUM'),
        sa.Column('uncovered_scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('resolution_recommendation', sa.Text(), nullable=False, server_default=''),
        sa.Column('resolution_system', sa.String(length=64), nullable=False, server_default='VERIFICATION'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='OPEN'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claim_gaps_gap_id', 'security_claim_gaps', ['gap_id'], unique=True)
    op.create_index('ix_security_claim_gaps_claim_id', 'security_claim_gaps', ['claim_id'])
    op.create_index('ix_security_claim_gaps_organization_id', 'security_claim_gaps', ['organization_id'])
    op.create_index('ix_security_claim_gaps_gap_type', 'security_claim_gaps', ['gap_type'])
    op.create_index('ix_security_claim_gaps_severity', 'security_claim_gaps', ['severity'])
    op.create_index('ix_security_claim_gaps_status', 'security_claim_gaps', ['status'])

    # 5. security_claim_conflicts
    op.create_table(
        'security_claim_conflicts',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('conflict_id', sa.String(length=64), nullable=False),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('conflict_category', sa.String(length=64), nullable=False, server_default='TRUE_CONFLICT'),
        sa.Column('primary_evidence_id', sa.String(length=64), nullable=False),
        sa.Column('conflicting_evidence_id', sa.String(length=64), nullable=False),
        sa.Column('observed_discrepancy', sa.Text(), nullable=False, server_default=''),
        sa.Column('analysis_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('is_genuine_contradiction', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('resolution_status', sa.String(length=32), nullable=False, server_default='UNRESOLVED'),
        sa.Column('resolution_notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claim_conflicts_conflict_id', 'security_claim_conflicts', ['conflict_id'], unique=True)
    op.create_index('ix_security_claim_conflicts_claim_id', 'security_claim_conflicts', ['claim_id'])
    op.create_index('ix_security_claim_conflicts_organization_id', 'security_claim_conflicts', ['organization_id'])
    op.create_index('ix_security_claim_conflicts_conflict_category', 'security_claim_conflicts', ['conflict_category'])
    op.create_index('ix_security_claim_conflicts_primary_evidence_id', 'security_claim_conflicts', ['primary_evidence_id'])
    op.create_index('ix_security_claim_conflicts_conflicting_evidence_id', 'security_claim_conflicts', ['conflicting_evidence_id'])
    op.create_index('ix_security_claim_conflicts_resolution_status', 'security_claim_conflicts', ['resolution_status'])

    # 6. security_claim_reviews
    op.create_table(
        'security_claim_reviews',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('review_id', sa.String(length=64), nullable=False),
        sa.Column('claim_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('action', sa.String(length=64), nullable=False, server_default='REVIEW'),
        sa.Column('reviewer', sa.String(length=128), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False, server_default=''),
        sa.Column('previous_status', sa.String(length=32), nullable=False, server_default='PROPOSED'),
        sa.Column('new_status', sa.String(length=32), nullable=False, server_default='UNDER_REVIEW'),
        sa.Column('details_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claim_reviews_review_id', 'security_claim_reviews', ['review_id'], unique=True)
    op.create_index('ix_security_claim_reviews_claim_id', 'security_claim_reviews', ['claim_id'])
    op.create_index('ix_security_claim_reviews_organization_id', 'security_claim_reviews', ['organization_id'])
    op.create_index('ix_security_claim_reviews_action', 'security_claim_reviews', ['action'])

    # 7. security_claim_dependencies
    op.create_table(
        'security_claim_dependencies',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('dependency_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('parent_claim_id', sa.String(length=64), nullable=False),
        sa.Column('dependent_claim_id', sa.String(length=64), nullable=False),
        sa.Column('dependency_type', sa.String(length=64), nullable=False, server_default='SUPPORTS'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_security_claim_dependencies_dependency_id', 'security_claim_dependencies', ['dependency_id'], unique=True)
    op.create_index('ix_security_claim_dependencies_organization_id', 'security_claim_dependencies', ['organization_id'])
    op.create_index('ix_security_claim_dependencies_parent_claim_id', 'security_claim_dependencies', ['parent_claim_id'])
    op.create_index('ix_security_claim_dependencies_dependent_claim_id', 'security_claim_dependencies', ['dependent_claim_id'])
    op.create_index('ix_security_claim_dependencies_dependency_type', 'security_claim_dependencies', ['dependency_type'])


def downgrade() -> None:
    op.drop_table('security_claim_dependencies')
    op.drop_table('security_claim_reviews')
    op.drop_table('security_claim_conflicts')
    op.drop_table('security_claim_gaps')
    op.drop_table('security_claim_evaluations')
    op.drop_table('security_claim_evidence_relations')
    op.drop_table('security_claims')

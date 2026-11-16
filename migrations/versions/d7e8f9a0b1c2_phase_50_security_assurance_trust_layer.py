"""Phase 50: Security Assurance, Confidence & Continuous Trust Layer

Revision ID: d7e8f9a0b1c2
Revises: c6d7e8f9a0b1
Create Date: 2026-09-12 23:30:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd7e8f9a0b1c2'
down_revision = 'c6d7e8f9a0b1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. security_assurance_assessments
    if 'security_assurance_assessments' not in existing_tables:
        op.create_table(
            'security_assurance_assessments',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('assurance_id', sa.String(length=64), nullable=False),
            sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
            sa.Column('project_id', sa.String(length=36), nullable=True),
            sa.Column('program_id', sa.String(length=36), nullable=True),
            sa.Column('subject_type', sa.String(length=64), nullable=False, server_default='SECURITY_CASE'),
            sa.Column('subject_id', sa.String(length=255), nullable=False, server_default=''),
            sa.Column('security_property', sa.String(length=255), nullable=False, server_default='AUTHORIZATION'),
            sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
            sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
            sa.Column('version', sa.String(length=64), nullable=False, server_default='1.0.0'),
            sa.Column('assurance_level', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('confidence_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('assurance_state', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('status', sa.String(length=32), nullable=False, server_default='ACTIVE'),
            sa.Column('evidence_quality', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('evidence_freshness', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('coverage_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('validation_strength', sa.String(length=32), nullable=False, server_default='NOT_VALIDATED'),
            sa.Column('consistency_state', sa.String(length=32), nullable=False, server_default='CONSISTENT'),
            sa.Column('contradiction_state', sa.String(length=32), nullable=False, server_default='NONE'),
            sa.Column('dependency_state', sa.String(length=32), nullable=False, server_default='HEALTHY'),
            sa.Column('change_exposure', sa.String(length=32), nullable=False, server_default='NO_MATERIAL_CHANGE'),
            sa.Column('supporting_evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('weakening_evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('validated_scope_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('unvalidated_scope_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('dependencies_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('lineage_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('explanation_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('review_required', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('review_reasons_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('analyst_annotations_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('is_overridden', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('override_details_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('calculated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('model_version', sa.String(length=32), nullable=False, server_default='v1.0.0'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        )
        op.create_index('ix_sec_asst_assurance_id', 'security_assurance_assessments', ['assurance_id'], unique=True)
        op.create_index('ix_sec_asst_org', 'security_assurance_assessments', ['organization_id'])
        op.create_index('ix_sec_asst_subject', 'security_assurance_assessments', ['subject_id'])
        op.create_index('ix_sec_asst_property', 'security_assurance_assessments', ['security_property'])
        op.create_index('ix_sec_asst_env', 'security_assurance_assessments', ['environment'])
        op.create_index('ix_sec_asst_ver', 'security_assurance_assessments', ['version'])
        op.create_index('ix_sec_asst_level', 'security_assurance_assessments', ['assurance_level'])
        op.create_index('ix_sec_asst_state', 'security_assurance_assessments', ['assurance_state'])

    # 2. security_assurance_history
    if 'security_assurance_history' not in existing_tables:
        op.create_table(
            'security_assurance_history',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('history_id', sa.String(length=64), nullable=False),
            sa.Column('assurance_id', sa.String(length=64), nullable=False),
            sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
            sa.Column('previous_level', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('new_level', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('previous_state', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('new_state', sa.String(length=32), nullable=False, server_default='UNKNOWN'),
            sa.Column('trigger_event', sa.String(length=64), nullable=False, server_default='EVALUATION'),
            sa.Column('trigger_reference_id', sa.String(length=64), nullable=True),
            sa.Column('inputs_snapshot_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('assessment_snapshot_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('reason', sa.Text(), nullable=False, server_default=''),
            sa.Column('model_version', sa.String(length=32), nullable=False, server_default='v1.0.0'),
            sa.Column('actor', sa.String(length=128), nullable=False, server_default='system'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        )
        op.create_index('ix_sec_asst_hist_id', 'security_assurance_history', ['history_id'], unique=True)
        op.create_index('ix_sec_asst_hist_aid', 'security_assurance_history', ['assurance_id'])
        op.create_index('ix_sec_asst_hist_org', 'security_assurance_history', ['organization_id'])
        op.create_index('ix_sec_asst_hist_trigger', 'security_assurance_history', ['trigger_event'])

    # 3. security_assurance_policy_thresholds
    if 'security_assurance_policy_thresholds' not in existing_tables:
        op.create_table(
            'security_assurance_policy_thresholds',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('policy_id', sa.String(length=64), nullable=False),
            sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
            sa.Column('project_id', sa.String(length=36), nullable=True),
            sa.Column('security_property', sa.String(length=255), nullable=False, server_default='*'),
            sa.Column('environment', sa.String(length=64), nullable=False, server_default='*'),
            sa.Column('minimum_acceptable_level', sa.String(length=32), nullable=False, server_default='HIGH'),
            sa.Column('warning_level', sa.String(length=32), nullable=False, server_default='MODERATE'),
            sa.Column('critical_level', sa.String(length=32), nullable=False, server_default='LOW'),
            sa.Column('max_evidence_age_hours', sa.Integer(), nullable=False, server_default='720'),
            sa.Column('require_direct_validation', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('auto_trigger_revalidation', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
            sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        )
        op.create_index('ix_sec_asst_pol_id', 'security_assurance_policy_thresholds', ['policy_id'], unique=True)
        op.create_index('ix_sec_asst_pol_org', 'security_assurance_policy_thresholds', ['organization_id'])
        op.create_index('ix_sec_asst_pol_prop', 'security_assurance_policy_thresholds', ['security_property'])
        op.create_index('ix_sec_asst_pol_env', 'security_assurance_policy_thresholds', ['environment'])


def downgrade() -> None:
    op.drop_table('security_assurance_policy_thresholds')
    op.drop_table('security_assurance_history')
    op.drop_table('security_assurance_assessments')

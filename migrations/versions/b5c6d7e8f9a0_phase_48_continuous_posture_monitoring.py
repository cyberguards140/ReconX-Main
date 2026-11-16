"""Phase 48: Continuous Security Posture Monitoring & Revalidation Orchestration

Revision ID: b5c6d7e8f9a0
Revises: a4b5c6d7e8f9
Create Date: 2026-09-12 22:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b5c6d7e8f9a0'
down_revision = 'a4b5c6d7e8f9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. security_changes
    op.create_table(
        'security_changes',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('change_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('program_id', sa.String(length=64), nullable=True),
        sa.Column('change_type', sa.String(length=64), nullable=False, server_default='NEW_DEPLOYMENT'),
        sa.Column('source', sa.String(length=64), nullable=False, server_default='CICD'),
        sa.Column('source_reference', sa.String(length=255), nullable=False, server_default=''),
        sa.Column('target_type', sa.String(length=64), nullable=False, server_default='ENDPOINT'),
        sa.Column('target_id', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=False, server_default=''),
        sa.Column('detected_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('effective_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('previous_state_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('new_state_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('change_scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('authorization_reference', sa.String(length=128), nullable=False, server_default='AUTHORIZED'),
        sa.Column('impact_status', sa.String(length=32), nullable=False, server_default='DETECTED'),
        sa.Column('impact_level', sa.String(length=32), nullable=False, server_default='NONE'),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('affected_assets_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_endpoints_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_controls_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_cases_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_claims_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_syntheses_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_assurance_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('affected_decisions_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('fingerprint', sa.String(length=64), nullable=False, server_default=''),
        sa.Column('provenance_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_security_changes_change_id', 'security_changes', ['change_id'], unique=True)
    op.create_index('ix_security_changes_organization_id', 'security_changes', ['organization_id'])
    op.create_index('ix_security_changes_project_id', 'security_changes', ['project_id'])
    op.create_index('ix_security_changes_program_id', 'security_changes', ['program_id'])
    op.create_index('ix_security_changes_change_type', 'security_changes', ['change_type'])
    op.create_index('ix_security_changes_target_type', 'security_changes', ['target_type'])
    op.create_index('ix_security_changes_target_id', 'security_changes', ['target_id'])
    op.create_index('ix_security_changes_impact_status', 'security_changes', ['impact_status'])
    op.create_index('ix_security_changes_fingerprint', 'security_changes', ['fingerprint'])

    # 2. security_change_groups
    op.create_table(
        'security_change_groups',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('group_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('group_type', sa.String(length=64), nullable=False, server_default='DEPLOYMENT_BATCH'),
        sa.Column('change_ids_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='ANALYZED'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_security_change_groups_group_id', 'security_change_groups', ['group_id'], unique=True)
    op.create_index('ix_security_change_groups_organization_id', 'security_change_groups', ['organization_id'])
    op.create_index('ix_security_change_groups_project_id', 'security_change_groups', ['project_id'])

    # 3. security_change_impacts
    op.create_table(
        'security_change_impacts',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('impact_id', sa.String(length=64), nullable=False),
        sa.Column('change_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('target_type', sa.String(length=64), nullable=False),
        sa.Column('target_id', sa.String(length=255), nullable=False),
        sa.Column('impact_type', sa.String(length=64), nullable=False, server_default='CASE_IMPACT'),
        sa.Column('impact_level', sa.String(length=32), nullable=False, server_default='MODERATE'),
        sa.Column('materiality', sa.String(length=32), nullable=False, server_default='MATERIAL'),
        sa.Column('blast_radius_category', sa.String(length=32), nullable=False, server_default='DIRECT'),
        sa.Column('reason', sa.Text(), nullable=False, server_default=''),
        sa.Column('dependency_path_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('analysis_version', sa.String(length=32), nullable=False, server_default='v48.1'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_security_change_impacts_impact_id', 'security_change_impacts', ['impact_id'], unique=True)
    op.create_index('ix_security_change_impacts_change_id', 'security_change_impacts', ['change_id'])
    op.create_index('ix_security_change_impacts_organization_id', 'security_change_impacts', ['organization_id'])
    op.create_index('ix_security_change_impacts_target_id', 'security_change_impacts', ['target_id'])

    # 4. revalidation_requirements
    op.create_table(
        'revalidation_requirements',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('requirement_id', sa.String(length=64), nullable=False),
        sa.Column('source_change_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('program_id', sa.String(length=64), nullable=True),
        sa.Column('target_type', sa.String(length=64), nullable=False, server_default='SECURITY_CASE'),
        sa.Column('target_id', sa.String(length=255), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False, server_default=''),
        sa.Column('affected_security_property', sa.String(length=255), nullable=False, server_default='AUTHORIZATION'),
        sa.Column('required_scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('required_environment', sa.String(length=64), nullable=False, server_default='production'),
        sa.Column('required_version', sa.String(length=64), nullable=False, server_default='1.0.0'),
        sa.Column('required_validation_type', sa.String(length=64), nullable=False, server_default='TARGETED_SECURITY_TEST'),
        sa.Column('priority', sa.String(length=32), nullable=False, server_default='HIGH'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='PENDING'),
        sa.Column('dependencies_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('due_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_revalidation_requirements_requirement_id', 'revalidation_requirements', ['requirement_id'], unique=True)
    op.create_index('ix_revalidation_requirements_source_change_id', 'revalidation_requirements', ['source_change_id'])
    op.create_index('ix_revalidation_requirements_organization_id', 'revalidation_requirements', ['organization_id'])
    op.create_index('ix_revalidation_requirements_target_id', 'revalidation_requirements', ['target_id'])
    op.create_index('ix_revalidation_requirements_status', 'revalidation_requirements', ['status'])
    op.create_index('ix_revalidation_requirements_priority', 'revalidation_requirements', ['priority'])

    # 5. revalidation_dependencies
    op.create_table(
        'revalidation_dependencies',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('upstream_requirement_id', sa.String(length=64), nullable=False),
        sa.Column('downstream_requirement_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('dependency_type', sa.String(length=32), nullable=False, server_default='PREREQUISITE'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_revalidation_dependencies_upstream', 'revalidation_dependencies', ['upstream_requirement_id'])
    op.create_index('ix_revalidation_dependencies_downstream', 'revalidation_dependencies', ['downstream_requirement_id'])
    op.create_index('ix_revalidation_dependencies_org', 'revalidation_dependencies', ['organization_id'])

    # 6. revalidation_events
    op.create_table(
        'revalidation_events',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('event_id', sa.String(length=64), nullable=False),
        sa.Column('requirement_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=64), nullable=False, server_default='org-default'),
        sa.Column('event_type', sa.String(length=64), nullable=False, server_default='STATUS_CHANGED'),
        sa.Column('previous_status', sa.String(length=32), nullable=False, server_default='PENDING'),
        sa.Column('new_status', sa.String(length=32), nullable=False, server_default='SCHEDULED'),
        sa.Column('actor', sa.String(length=128), nullable=False, server_default='system'),
        sa.Column('notes', sa.Text(), nullable=False, server_default=''),
        sa.Column('evidence_ids_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    )
    op.create_index('ix_revalidation_events_event_id', 'revalidation_events', ['event_id'], unique=True)
    op.create_index('ix_revalidation_events_requirement_id', 'revalidation_events', ['requirement_id'])
    op.create_index('ix_revalidation_events_org', 'revalidation_events', ['organization_id'])


def downgrade() -> None:
    op.drop_table('revalidation_events')
    op.drop_table('revalidation_dependencies')
    op.drop_table('revalidation_requirements')
    op.drop_table('security_change_impacts')
    op.drop_table('security_change_groups')
    op.drop_table('security_changes')

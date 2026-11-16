"""Phase 44: Security Evidence Federation, Provenance & Verifiable Proof Exchange

Revision ID: x1f2a3b4c5d6
Revises: w0e1f2a3b4c5
Create Date: 2026-09-12 19:15:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'x1f2a3b4c5d6'
down_revision = 'w0e1f2a3b4c5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. security_evidence_references
    op.create_table(
        'security_evidence_references',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('evidence_reference_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('program_id', sa.String(length=36), nullable=True),
        sa.Column('source_type', sa.String(length=64), nullable=False, server_default='LOCAL'),
        sa.Column('source_id', sa.String(length=128), nullable=False),
        sa.Column('source_system', sa.String(length=128), nullable=False, server_default='horizon'),
        sa.Column('source_instance', sa.String(length=128), nullable=False, server_default='default'),
        sa.Column('evidence_type', sa.String(length=64), nullable=False),
        sa.Column('evidence_classification', sa.String(length=32), nullable=False, server_default='INTERNAL'),
        sa.Column('content_reference', sa.String(length=512), nullable=False, server_default=''),
        sa.Column('content_hash', sa.String(length=64), nullable=False),
        sa.Column('content_hash_algorithm', sa.String(length=32), nullable=False, server_default='SHA-256'),
        sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('validated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('producer', sa.String(length=128), nullable=False, server_default='system'),
        sa.Column('producer_type', sa.String(length=64), nullable=False, server_default='AGENT'),
        sa.Column('scope_reference', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('authorization_reference', sa.String(length=128), nullable=False, server_default='AUTHORIZED'),
        sa.Column('environment_reference', sa.String(length=64), nullable=False, server_default='production'),
        sa.Column('asset_reference', sa.String(length=128), nullable=True),
        sa.Column('service_reference', sa.String(length=128), nullable=True),
        sa.Column('endpoint_reference', sa.String(length=255), nullable=True),
        sa.Column('version_reference', sa.String(length=64), nullable=True),
        sa.Column('configuration_reference', sa.String(length=128), nullable=True),
        sa.Column('provenance_reference', sa.String(length=64), nullable=True),
        sa.Column('integrity_status', sa.String(length=32), nullable=False, server_default='UNVERIFIED'),
        sa.Column('applicability_status', sa.String(length=32), nullable=False, server_default='APPLICABLE'),
        sa.Column('freshness_status', sa.String(length=32), nullable=False, server_default='FRESH'),
        sa.Column('authorization_status', sa.String(length=32), nullable=False, server_default='AUTHORIZED'),
        sa.Column('retention_policy_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('sharing_policy_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_ev_ref_id', 'security_evidence_references', ['evidence_reference_id'], unique=True)
    op.create_index('ix_sec_ev_ref_org', 'security_evidence_references', ['organization_id'])
    op.create_index('ix_sec_ev_ref_proj', 'security_evidence_references', ['project_id'])
    op.create_index('ix_sec_ev_ref_source_type', 'security_evidence_references', ['source_type'])
    op.create_index('ix_sec_ev_ref_source_id', 'security_evidence_references', ['source_id'])
    op.create_index('ix_sec_ev_ref_hash', 'security_evidence_references', ['content_hash'])
    op.create_index('ix_sec_ev_ref_class', 'security_evidence_references', ['evidence_classification'])
    op.create_index('ix_sec_ev_ref_integ', 'security_evidence_references', ['integrity_status'])
    op.create_index('ix_sec_ev_ref_app', 'security_evidence_references', ['applicability_status'])

    # 2. security_evidence_provenance
    op.create_table(
        'security_evidence_provenance',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('provenance_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('evidence_reference_id', sa.String(length=64), nullable=False),
        sa.Column('producer_type', sa.String(length=64), nullable=False, server_default='AGENT'),
        sa.Column('producer_id', sa.String(length=128), nullable=False, server_default='horizon_agent'),
        sa.Column('source_system', sa.String(length=128), nullable=False, server_default='horizon'),
        sa.Column('source_instance', sa.String(length=128), nullable=False, server_default='default'),
        sa.Column('tool_name', sa.String(length=128), nullable=False, server_default='horizon'),
        sa.Column('tool_version', sa.String(length=64), nullable=False, server_default='phase_44'),
        sa.Column('ruleset_version', sa.String(length=64), nullable=False, server_default='v1.0'),
        sa.Column('model_version', sa.String(length=64), nullable=False, server_default='default'),
        sa.Column('environment', sa.String(length=64), nullable=False, server_default='production'),
        sa.Column('target_reference', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('asset_reference', sa.String(length=128), nullable=True),
        sa.Column('endpoint_reference', sa.String(length=255), nullable=True),
        sa.Column('scope_reference', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('authorization_reference', sa.String(length=128), nullable=False, server_default='AUTHORIZED'),
        sa.Column('configuration_reference', sa.String(length=128), nullable=False, server_default=''),
        sa.Column('execution_reference', sa.String(length=128), nullable=False, server_default=''),
        sa.Column('parent_evidence_id', sa.String(length=64), nullable=True),
        sa.Column('derived_from_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('provenance_chain_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('observed_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('validated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_ev_prov_id', 'security_evidence_provenance', ['provenance_id'], unique=True)
    op.create_index('ix_sec_ev_prov_ref', 'security_evidence_provenance', ['evidence_reference_id'])
    op.create_index('ix_sec_ev_prov_org', 'security_evidence_provenance', ['organization_id'])

    # 3. security_evidence_sources
    op.create_table(
        'security_evidence_sources',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('source_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('name', sa.String(length=128), nullable=False),
        sa.Column('source_type', sa.String(length=64), nullable=False, server_default='INTEGRATION'),
        sa.Column('integration_reference', sa.String(length=64), nullable=True),
        sa.Column('trust_level', sa.String(length=32), nullable=False, server_default='LIMITED'),
        sa.Column('authentication_method', sa.String(length=64), nullable=False, server_default='API_KEY'),
        sa.Column('provenance_capability', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('integrity_capability', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('timestamp_reliability', sa.Float(), nullable=False, server_default='0.9'),
        sa.Column('scope_reliability', sa.Float(), nullable=False, server_default='0.9'),
        sa.Column('authorization_reliability', sa.Float(), nullable=False, server_default='0.9'),
        sa.Column('historical_reliability', sa.Float(), nullable=False, server_default='0.9'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='ACTIVE'),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_ev_src_id', 'security_evidence_sources', ['source_id'], unique=True)
    op.create_index('ix_sec_ev_src_name', 'security_evidence_sources', ['name'])
    op.create_index('ix_sec_ev_src_org', 'security_evidence_sources', ['organization_id'])
    op.create_index('ix_sec_ev_src_trust', 'security_evidence_sources', ['trust_level'])

    # 4. security_evidence_packages
    op.create_table(
        'security_evidence_packages',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('package_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('package_version', sa.String(length=32), nullable=False, server_default='1.0'),
        sa.Column('purpose', sa.Text(), nullable=False),
        sa.Column('producer', sa.String(length=128), nullable=False),
        sa.Column('consumer', sa.String(length=128), nullable=False, server_default='*'),
        sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('authorization', sa.String(length=128), nullable=False, server_default='AUTHORIZED'),
        sa.Column('classification', sa.String(length=32), nullable=False, server_default='CONFIDENTIAL'),
        sa.Column('evidence_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('proof_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('provenance_manifest_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('integrity_manifest_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('redaction_manifest_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('limitations_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('sharing_policy_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('signature_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='CREATED'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_ev_pkg_id', 'security_evidence_packages', ['package_id'], unique=True)
    op.create_index('ix_sec_ev_pkg_org', 'security_evidence_packages', ['organization_id'])
    op.create_index('ix_sec_ev_pkg_status', 'security_evidence_packages', ['status'])

    # 5. security_evidence_shares
    op.create_table(
        'security_evidence_shares',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('share_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('evidence_reference_id', sa.String(length=64), nullable=True),
        sa.Column('package_id', sa.String(length=64), nullable=True),
        sa.Column('shared_by', sa.String(length=128), nullable=False),
        sa.Column('shared_with_org', sa.String(length=36), nullable=False),
        sa.Column('shared_with_project', sa.String(length=36), nullable=True),
        sa.Column('purpose', sa.Text(), nullable=False, server_default=''),
        sa.Column('permissions_json', sa.Text(), nullable=False, server_default='["VIEW", "VERIFY"]'),
        sa.Column('classification', sa.String(length=32), nullable=False, server_default='CONFIDENTIAL'),
        sa.Column('valid_from', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='ACTIVE'),
        sa.Column('revocation_reason', sa.Text(), nullable=False, server_default=''),
        sa.Column('revoked_by', sa.String(length=128), nullable=True),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_ev_share_id', 'security_evidence_shares', ['share_id'], unique=True)
    op.create_index('ix_sec_ev_share_org', 'security_evidence_shares', ['organization_id'])
    op.create_index('ix_sec_ev_share_target_org', 'security_evidence_shares', ['shared_with_org'])
    op.create_index('ix_sec_ev_share_ref', 'security_evidence_shares', ['evidence_reference_id'])
    op.create_index('ix_sec_ev_share_pkg', 'security_evidence_shares', ['package_id'])

    # 6. security_proof_exchanges
    op.create_table(
        'security_proof_exchanges',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('exchange_id', sa.String(length=64), nullable=False),
        sa.Column('source_organization', sa.String(length=36), nullable=False),
        sa.Column('source_project', sa.String(length=36), nullable=True),
        sa.Column('source_program', sa.String(length=36), nullable=True),
        sa.Column('consumer_organization', sa.String(length=36), nullable=False),
        sa.Column('consumer_project', sa.String(length=36), nullable=True),
        sa.Column('consumer_program', sa.String(length=36), nullable=True),
        sa.Column('proof_reference', sa.String(length=64), nullable=False),
        sa.Column('purpose', sa.Text(), nullable=False),
        sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('authorization', sa.String(length=128), nullable=False, server_default='DEFAULT'),
        sa.Column('classification', sa.String(length=32), nullable=False, server_default='CONFIDENTIAL'),
        sa.Column('sharing_policy_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('verification_requirements_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('status', sa.String(length=32), nullable=False, server_default='REQUESTED'),
        sa.Column('reviewed_by', sa.String(length=128), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('review_comments', sa.Text(), nullable=False, server_default=''),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_proof_ex_id', 'security_proof_exchanges', ['exchange_id'], unique=True)
    op.create_index('ix_sec_proof_ex_src_org', 'security_proof_exchanges', ['source_organization'])
    op.create_index('ix_sec_proof_ex_con_org', 'security_proof_exchanges', ['consumer_organization'])
    op.create_index('ix_sec_proof_ex_ref', 'security_proof_exchanges', ['proof_reference'])
    op.create_index('ix_sec_proof_ex_status', 'security_proof_exchanges', ['status'])

    # 7. security_evidence_conflicts
    op.create_table(
        'security_evidence_conflicts',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('conflict_id', sa.String(length=64), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False, server_default='org-default'),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('evidence_references_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('conflict_type', sa.String(length=64), nullable=False, server_default='CONTRADICTORY_OBSERVATION'),
        sa.Column('observed_difference', sa.Text(), nullable=False, server_default=''),
        sa.Column('scope', sa.String(length=255), nullable=False, server_default='*'),
        sa.Column('methodology', sa.String(length=128), nullable=False, server_default='EMPIRICAL'),
        sa.Column('resolution_status', sa.String(length=32), nullable=False, server_default='OPEN'),
        sa.Column('resolution_reference', sa.String(length=128), nullable=False, server_default=''),
        sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_sec_ev_cnf_id', 'security_evidence_conflicts', ['conflict_id'], unique=True)
    op.create_index('ix_sec_ev_cnf_org', 'security_evidence_conflicts', ['organization_id'])
    op.create_index('ix_sec_ev_cnf_sub', 'security_evidence_conflicts', ['subject'])
    op.create_index('ix_sec_ev_cnf_st', 'security_evidence_conflicts', ['resolution_status'])


def downgrade() -> None:
    op.drop_table('security_evidence_conflicts')
    op.drop_table('security_proof_exchanges')
    op.drop_table('security_evidence_shares')
    op.drop_table('security_evidence_packages')
    op.drop_table('security_evidence_sources')
    op.drop_table('security_evidence_provenance')
    op.drop_table('security_evidence_references')

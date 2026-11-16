"""Phase 97: Assurance Governance, Trust Boundaries & Policy Intelligence Engine (HAGTPIE).

Revision ID: 97a1b2c3d4e5
Revises: 96a1b2c3d4e5
Create Date: 2026-09-18 21:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '97a1b2c3d4e5'
down_revision = '96a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. governance_scopes
    if 'governance_scopes' not in existing_tables:
        op.create_table(
            'governance_scopes',
            sa.Column('scope_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('scope_name', sa.String(128), nullable=False),
            sa.Column('scope_type', sa.String(32), nullable=False),  # PROJECT, ENVIRONMENT, ASSET_GROUP, TRUST_ZONE
            sa.Column('target_criteria', sa.JSON(), nullable=False),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_scopes_proj_env', 'governance_scopes', ['project_id', 'environment_id'])

    # 2. governance_policies
    if 'governance_policies' not in existing_tables:
        op.create_table(
            'governance_policies',
            sa.Column('policy_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('policy_name', sa.String(256), nullable=False),
            sa.Column('policy_type', sa.String(64), nullable=False),
            sa.Column('scope_id', sa.String(64), nullable=True),
            sa.Column('current_version', sa.String(32), nullable=False, server_default='1.0'),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
            sa.Column('effective_until', sa.DateTime(timezone=True), nullable=True),
            sa.Column('exceptions_allowed', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('approval_requirements', sa.JSON(), nullable=True),
            sa.Column('review_frequency_days', sa.Integer(), nullable=False, server_default='90'),
            sa.Column('freshness_requirements_hours', sa.Float(), nullable=False, server_default='24.0'),
            sa.Column('source', sa.String(128), nullable=False, server_default='AUTHORIZED_USER'),
            sa.Column('provenance', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_policies_proj_status', 'governance_policies', ['project_id', 'status'])
        op.create_index('ix_gov_policies_type', 'governance_policies', ['policy_type'])

    # 3. governance_policy_versions
    if 'governance_policy_versions' not in existing_tables:
        op.create_table(
            'governance_policy_versions',
            sa.Column('version_id', sa.String(64), primary_key=True),
            sa.Column('policy_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('version_number', sa.String(32), nullable=False),
            sa.Column('policy_text', sa.Text(), nullable=False),
            sa.Column('specification', sa.JSON(), nullable=False),
            sa.Column('checksum', sa.String(64), nullable=False),
            sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
            sa.Column('effective_until', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_by', sa.String(128), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_policy_versions_pol_ver', 'governance_policy_versions', ['policy_id', 'version_number'])

    # 4. governance_requirements
    if 'governance_requirements' not in existing_tables:
        op.create_table(
            'governance_requirements',
            sa.Column('requirement_id', sa.String(64), primary_key=True),
            sa.Column('policy_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('title', sa.String(256), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('target_entity_type', sa.String(64), nullable=False),  # SECURITY_CONTROL, ASSURANCE_OBJECTIVE, ASSET
            sa.Column('target_entity_ids', sa.JSON(), nullable=False),
            sa.Column('validation_procedure_ids', sa.JSON(), nullable=True),
            sa.Column('constraints', sa.JSON(), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_reqs_pol_target', 'governance_requirements', ['policy_id', 'target_entity_type'])

    # 5. governance_applicability
    if 'governance_applicability' not in existing_tables:
        op.create_table(
            'governance_applicability',
            sa.Column('applicability_id', sa.String(64), primary_key=True),
            sa.Column('policy_id', sa.String(64), nullable=False),
            sa.Column('requirement_id', sa.String(64), nullable=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('target_entity_type', sa.String(64), nullable=False),
            sa.Column('applicability_state', sa.String(32), nullable=False),  # APPLIES, DOES_NOT_APPLY, CONDITIONALLY_APPLIES, UNKNOWN, CONFLICTING
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('conditions', sa.JSON(), nullable=True),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_app_proj_target', 'governance_applicability', ['project_id', 'target_entity_id'])

    # 6. governance_policy_conflicts
    if 'governance_policy_conflicts' not in existing_tables:
        op.create_table(
            'governance_policy_conflicts',
            sa.Column('conflict_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('policy_a_id', sa.String(64), nullable=False),
            sa.Column('requirement_a_id', sa.String(64), nullable=False),
            sa.Column('policy_b_id', sa.String(64), nullable=False),
            sa.Column('requirement_b_id', sa.String(64), nullable=False),
            sa.Column('affected_entity_ids', sa.JSON(), nullable=False),
            sa.Column('conflict_description', sa.Text(), nullable=False),
            sa.Column('resolution_status', sa.String(32), nullable=False, server_default='UNRESOLVED'),
            sa.Column('resolution_notes', sa.Text(), nullable=True),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index('ix_gov_conflicts_proj_status', 'governance_policy_conflicts', ['project_id', 'resolution_status'])

    # 7. governance_policy_dependencies
    if 'governance_policy_dependencies' not in existing_tables:
        op.create_table(
            'governance_policy_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('source_policy_id', sa.String(64), nullable=False),
            sa.Column('target_policy_id', sa.String(64), nullable=False),
            sa.Column('relationship_type', sa.String(32), nullable=False),  # REQUIRES, EXTENDS, SUPERSEDES, REFERENCES
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_pol_deps_src_tgt', 'governance_policy_dependencies', ['source_policy_id', 'target_policy_id'])

    # 8. assurance_owners
    if 'assurance_owners' not in existing_tables:
        op.create_table(
            'assurance_owners',
            sa.Column('owner_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('owner_type', sa.String(32), nullable=False),  # HUMAN_USER, TEAM, ESCALATION_GROUP
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('email', sa.String(128), nullable=True),
            sa.Column('department', sa.String(128), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_owners_proj_type', 'assurance_owners', ['project_id', 'owner_type'])

    # 9. assurance_ownership
    if 'assurance_ownership' not in existing_tables:
        op.create_table(
            'assurance_ownership',
            sa.Column('ownership_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('owner_id', sa.String(64), nullable=False),
            sa.Column('entity_type', sa.String(64), nullable=False),  # CONTROL, OBJECTIVE, ASSURANCE, EXCEPTION, POLICY
            sa.Column('entity_id', sa.String(128), nullable=False),
            sa.Column('ownership_category', sa.String(32), nullable=False),  # CONTROL_OWNER, OBJECTIVE_OWNER, etc.
            sa.Column('ownership_state', sa.String(32), nullable=False, server_default='ASSIGNED'),
            sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
            sa.Column('effective_until', sa.DateTime(timezone=True), nullable=True),
            sa.Column('assigned_by', sa.String(128), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_ownership_ent', 'assurance_ownership', ['project_id', 'entity_type', 'entity_id'])
        op.create_index('ix_assurance_ownership_owner', 'assurance_ownership', ['owner_id'])

    # 10. ownership_delegations
    if 'ownership_delegations' not in existing_tables:
        op.create_table(
            'ownership_delegations',
            sa.Column('delegation_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('ownership_id', sa.String(64), nullable=False),
            sa.Column('delegator_owner_id', sa.String(64), nullable=False),
            sa.Column('delegatee_owner_id', sa.String(64), nullable=False),
            sa.Column('delegation_reason', sa.Text(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
            sa.Column('effective_until', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_ownership_del_owner', 'ownership_delegations', ['delegator_owner_id', 'delegatee_owner_id'])

    # 11. ownership_conflicts
    if 'ownership_conflicts' not in existing_tables:
        op.create_table(
            'ownership_conflicts',
            sa.Column('conflict_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('entity_type', sa.String(64), nullable=False),
            sa.Column('entity_id', sa.String(128), nullable=False),
            sa.Column('conflict_type', sa.String(32), nullable=False),  # UNASSIGNED, AMBIGUOUS, MULTIPLE_PRIMARY
            sa.Column('competing_owner_ids', sa.JSON(), nullable=True),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('resolution_state', sa.String(32), nullable=False, server_default='UNRESOLVED'),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index('ix_ownership_conflicts_ent', 'ownership_conflicts', ['project_id', 'entity_type', 'entity_id'])

    # 12. trust_zones
    if 'trust_zones' not in existing_tables:
        op.create_table(
            'trust_zones',
            sa.Column('zone_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('zone_name', sa.String(128), nullable=False),
            sa.Column('zone_tier', sa.Integer(), nullable=False, server_default='0'),  # 0: Untrusted/Internet, 1: CDN, 2: App, 3: Internal, 4: Data
            sa.Column('data_classification', sa.String(64), nullable=False, server_default='INTERNAL'),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_zones_proj_name', 'trust_zones', ['project_id', 'zone_name'])

    # 13. trust_boundaries
    if 'trust_boundaries' not in existing_tables:
        op.create_table(
            'trust_boundaries',
            sa.Column('boundary_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('boundary_name', sa.String(128), nullable=False),
            sa.Column('source_zone_id', sa.String(64), nullable=False),
            sa.Column('destination_zone_id', sa.String(64), nullable=False),
            sa.Column('boundary_controls', sa.JSON(), nullable=True),
            sa.Column('trust_state', sa.String(32), nullable=False, server_default='OBSERVED'),
            sa.Column('inspection_level', sa.String(32), nullable=False, server_default='STRICT'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_boundaries_zones', 'trust_boundaries', ['source_zone_id', 'destination_zone_id'])

    # 14. boundary_crossings
    if 'boundary_crossings' not in existing_tables:
        op.create_table(
            'boundary_crossings',
            sa.Column('crossing_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('boundary_id', sa.String(64), nullable=False),
            sa.Column('asset_id', sa.String(128), nullable=False),
            sa.Column('endpoint', sa.String(256), nullable=True),
            sa.Column('direction', sa.String(16), nullable=False, server_default='INGRESS'),  # INGRESS, EGRESS, BIDIRECTIONAL
            sa.Column('authentication_context', sa.String(64), nullable=True),
            sa.Column('authorization_context', sa.String(64), nullable=True),
            sa.Column('crossing_state', sa.String(32), nullable=False, server_default='BOUNDARY_PRESENT'),
            sa.Column('associated_control_ids', sa.JSON(), nullable=True),
            sa.Column('associated_objective_ids', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_boundary_crossings_bnd_asset', 'boundary_crossings', ['boundary_id', 'asset_id'])

    # 15. trust_dependencies
    if 'trust_dependencies' not in existing_tables:
        op.create_table(
            'trust_dependencies',
            sa.Column('dependency_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_objective_id', sa.String(128), nullable=False),
            sa.Column('boundary_id', sa.String(64), nullable=False),
            sa.Column('crossing_id', sa.String(64), nullable=True),
            sa.Column('trust_state', sa.String(32), nullable=False, server_default='VALIDATED'),
            sa.Column('freshness_window_hours', sa.Float(), nullable=False, server_default='24.0'),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_deps_obj_bnd', 'trust_dependencies', ['assurance_objective_id', 'boundary_id'])

    # 16. governance_exceptions
    if 'governance_exceptions' not in existing_tables:
        op.create_table(
            'governance_exceptions',
            sa.Column('exception_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('policy_id', sa.String(64), nullable=False),
            sa.Column('requirement_id', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('reason', sa.Text(), nullable=False),
            sa.Column('requested_by', sa.String(128), nullable=False),
            sa.Column('approved_by', sa.String(128), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='REQUESTED'),
            sa.Column('freshness', sa.String(32), nullable=False, server_default='FRESH'),
            sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
            sa.Column('effective_until', sa.DateTime(timezone=True), nullable=False),
            sa.Column('review_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('compensating_control_ids', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_exceptions_proj_status', 'governance_exceptions', ['project_id', 'status'])
        op.create_index('ix_gov_exceptions_exp', 'governance_exceptions', ['effective_until'])

    # 17. exception_approvals
    if 'exception_approvals' not in existing_tables:
        op.create_table(
            'exception_approvals',
            sa.Column('approval_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('approver_id', sa.String(128), nullable=False),
            sa.Column('approver_role', sa.String(64), nullable=False),
            sa.Column('decision', sa.String(32), nullable=False),  # APPROVED, REJECTED
            sa.Column('justification', sa.Text(), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('approved_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_exc_approvals_exc_app', 'exception_approvals', ['exception_id', 'approver_id'])

    # 18. exception_reviews
    if 'exception_reviews' not in existing_tables:
        op.create_table(
            'exception_reviews',
            sa.Column('review_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('reviewer_id', sa.String(128), nullable=False),
            sa.Column('review_decision', sa.String(32), nullable=False),  # EXTENDED, REVOKED, MODIFIED, CLOSED
            sa.Column('review_notes', sa.Text(), nullable=False),
            sa.Column('next_review_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_exc_reviews_exc', 'exception_reviews', ['exception_id'])

    # 19. compensating_controls
    if 'compensating_controls' not in existing_tables:
        op.create_table(
            'compensating_controls',
            sa.Column('comp_id', sa.String(64), primary_key=True),
            sa.Column('exception_id', sa.String(64), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('control_id', sa.String(128), nullable=False),
            sa.Column('validation_procedure_ids', sa.JSON(), nullable=True),
            sa.Column('evidence_ids', sa.JSON(), nullable=True),
            sa.Column('state', sa.String(32), nullable=False, server_default='COMPENSATING_CONTROL_PRESENT'),
            sa.Column('last_validated_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_comp_ctrls_exc_ctrl', 'compensating_controls', ['exception_id', 'control_id'])

    # 20. governance_assumptions
    if 'governance_assumptions' not in existing_tables:
        op.create_table(
            'governance_assumptions',
            sa.Column('assumption_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('title', sa.String(256), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('target_entity_ids', sa.JSON(), nullable=False),
            sa.Column('state', sa.String(32), nullable=False, server_default='SUPPORTED'),
            sa.Column('validation_procedure_id', sa.String(64), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_assump_proj_state', 'governance_assumptions', ['project_id', 'state'])

    # 21. governance_decisions
    if 'governance_decisions' not in existing_tables:
        op.create_table(
            'governance_decisions',
            sa.Column('decision_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('decision_type', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('actor_id', sa.String(128), nullable=False),
            sa.Column('actor_role', sa.String(64), nullable=False),
            sa.Column('decision', sa.String(32), nullable=False),
            sa.Column('rationale', sa.Text(), nullable=False),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_decisions_proj_target', 'governance_decisions', ['project_id', 'target_entity_id'])

    # 22. governance_reviews
    if 'governance_reviews' not in existing_tables:
        op.create_table(
            'governance_reviews',
            sa.Column('review_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('policy_id', sa.String(64), nullable=True),
            sa.Column('owner_id', sa.String(64), nullable=True),
            sa.Column('review_state', sa.String(32), nullable=False, server_default='SCHEDULED'),
            sa.Column('scheduled_for', sa.DateTime(timezone=True), nullable=False),
            sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
            sa.Column('findings', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_reviews_proj_sched', 'governance_reviews', ['project_id', 'scheduled_for'])

    # 23. governance_events
    if 'governance_events' not in existing_tables:
        op.create_table(
            'governance_events',
            sa.Column('event_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('event_type', sa.String(64), nullable=False),
            sa.Column('entity_id', sa.String(128), nullable=False),
            sa.Column('actor', sa.String(128), nullable=False),
            sa.Column('payload', sa.JSON(), nullable=False),
            sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_events_proj_type', 'governance_events', ['project_id', 'event_type'])

    # 24. governance_gaps
    if 'governance_gaps' not in existing_tables:
        op.create_table(
            'governance_gaps',
            sa.Column('gap_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('gap_type', sa.String(64), nullable=False),  # MISSING_OWNER, AMBIGUOUS_OWNER, etc.
            sa.Column('target_entity_type', sa.String(64), nullable=False),
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('remediation_action', sa.String(128), nullable=False),
            sa.Column('information_gain_potential', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('status', sa.String(32), nullable=False, server_default='OPEN'),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index('ix_gov_gaps_proj_type', 'governance_gaps', ['project_id', 'gap_type'])

    # 25. governance_blind_spots
    if 'governance_blind_spots' not in existing_tables:
        op.create_table(
            'governance_blind_spots',
            sa.Column('blind_spot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('category', sa.String(64), nullable=False),  # OWNER_BLIND_SPOT, POLICY_BLIND_SPOT, etc.
            sa.Column('target_entity_id', sa.String(128), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_blind_spots_proj_cat', 'governance_blind_spots', ['project_id', 'category'])

    # 26. assurance_validity_records
    if 'assurance_validity_records' not in existing_tables:
        op.create_table(
            'assurance_validity_records',
            sa.Column('validity_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_objective_id', sa.String(128), nullable=False),
            sa.Column('validity_state', sa.String(32), nullable=False),  # VALID, CONDITIONALLY_VALID, REQUIRES_REVIEW, STALE, INVALIDATED, CONTRADICTED, UNKNOWN
            sa.Column('supporting_conditions', sa.JSON(), nullable=False),
            sa.Column('failed_conditions', sa.JSON(), nullable=False),
            sa.Column('unknown_conditions', sa.JSON(), nullable=False),
            sa.Column('stale_conditions', sa.JSON(), nullable=False),
            sa.Column('required_actions', sa.JSON(), nullable=False),
            sa.Column('explanation', sa.Text(), nullable=False),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='97.1'),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assurance_validity_proj_obj', 'assurance_validity_records', ['project_id', 'assurance_objective_id'])

    # 27. governance_snapshots
    if 'governance_snapshots' not in existing_tables:
        op.create_table(
            'governance_snapshots',
            sa.Column('snapshot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('policy_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('owner_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('boundary_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('exception_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('validity_summary', sa.JSON(), nullable=False),
            sa.Column('gap_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('checksum', sa.String(64), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_snapshots_proj_env', 'governance_snapshots', ['project_id', 'environment_id'])

    # 28. governance_drift
    if 'governance_drift' not in existing_tables:
        op.create_table(
            'governance_drift',
            sa.Column('drift_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('baseline_snapshot_id', sa.String(64), nullable=False),
            sa.Column('target_snapshot_id', sa.String(64), nullable=False),
            sa.Column('drift_state', sa.String(32), nullable=False),  # STABLE, CHANGED, SIGNIFICANTLY_CHANGED, DEGRADED, IMPROVED
            sa.Column('drift_classes', sa.JSON(), nullable=False),
            sa.Column('affected_assurance_ids', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_gov_drift_proj_snaps', 'governance_drift', ['project_id', 'baseline_snapshot_id', 'target_snapshot_id'])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    tables = [
        'governance_drift',
        'governance_snapshots',
        'assurance_validity_records',
        'governance_blind_spots',
        'governance_gaps',
        'governance_events',
        'governance_reviews',
        'governance_decisions',
        'governance_assumptions',
        'compensating_controls',
        'exception_reviews',
        'exception_approvals',
        'governance_exceptions',
        'trust_dependencies',
        'boundary_crossings',
        'trust_boundaries',
        'trust_zones',
        'ownership_conflicts',
        'ownership_delegations',
        'assurance_ownership',
        'assurance_owners',
        'governance_policy_dependencies',
        'governance_policy_conflicts',
        'governance_applicability',
        'governance_requirements',
        'governance_policy_versions',
        'governance_policies',
        'governance_scopes',
    ]
    for table in tables:
        if table in existing_tables:
            op.drop_table(table)

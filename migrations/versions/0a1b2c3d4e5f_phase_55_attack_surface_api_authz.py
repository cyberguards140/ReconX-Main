"""Phase 55: Attack Surface Intelligence, API Security Analysis, Authentication-Aware Assessment & Cross-Endpoint Correlation

Revision ID: 0a1b2c3d4e5f
Revises: f9a0b1c2d3e4
Create Date: 2026-09-13 14:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0a1b2c3d4e5f'
down_revision = 'f9a0b1c2d3e4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. applications
    if 'applications' not in existing_tables:
        op.create_table(
            'applications',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('name', sa.String(length=255), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('base_url', sa.String(length=2048), nullable=False),
            sa.Column('app_type', sa.String(length=50), nullable=False, server_default='REST'),
            sa.Column('status', sa.String(length=30), nullable=False, server_default='ACTIVE', index=True),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 2. application_assets
    if 'application_assets' not in existing_tables:
        op.create_table(
            'application_assets',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('host', sa.String(length=255), nullable=False, index=True),
            sa.Column('port', sa.Integer(), nullable=False, server_default='443'),
            sa.Column('service', sa.String(length=50), nullable=False, server_default='https'),
            sa.Column('role', sa.String(length=50), nullable=False, server_default='PRIMARY'),
            sa.Column('metadata_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 3. api_specifications
    if 'api_specifications' not in existing_tables:
        op.create_table(
            'api_specifications',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('spec_type', sa.String(length=50), nullable=False, server_default='OPENAPI'),
            sa.Column('version', sa.String(length=32), nullable=False, server_default='3.0.0'),
            sa.Column('source_url', sa.String(length=2048), nullable=True),
            sa.Column('title', sa.String(length=255), nullable=False),
            sa.Column('raw_spec', sa.Text(), nullable=False),
            sa.Column('parsed_summary_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 4. api_operations
    if 'api_operations' not in existing_tables:
        op.create_table(
            'api_operations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('spec_id', sa.String(length=36), nullable=True, index=True),
            sa.Column('operation_id', sa.String(length=255), nullable=True, index=True),
            sa.Column('path', sa.String(length=2048), nullable=False, index=True),
            sa.Column('http_method', sa.String(length=10), nullable=False, index=True),
            sa.Column('summary', sa.String(length=512), nullable=True),
            sa.Column('parameters_schema_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('request_body_schema_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('response_schema_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('auth_scopes_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('is_observed', sa.Boolean(), nullable=False, server_default=sa.text('1')),
            sa.Column('deprecated', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 5. app_authentication_contexts
    if 'app_authentication_contexts' not in existing_tables:
        op.create_table(
            'app_authentication_contexts',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('context_type', sa.String(length=32), nullable=False, server_default='UNAUTHENTICATED', index=True),
            sa.Column('role_name', sa.String(length=64), nullable=False, server_default='anonymous'),
            sa.Column('header_template_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('session_state_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('description', sa.String(length=512), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 6. resource_relationships
    if 'resource_relationships' not in existing_tables:
        op.create_table(
            'resource_relationships',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('source_resource_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('source_identifier', sa.String(length=255), nullable=False, index=True),
            sa.Column('target_resource_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('target_identifier', sa.String(length=255), nullable=False, index=True),
            sa.Column('relationship_type', sa.String(length=32), nullable=False, server_default='REFERENCES', index=True),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 7. endpoint_relationships
    if 'endpoint_relationships' not in existing_tables:
        op.create_table(
            'endpoint_relationships',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('source_endpoint', sa.String(length=2048), nullable=False, index=True),
            sa.Column('source_method', sa.String(length=10), nullable=False, server_default='GET'),
            sa.Column('target_endpoint', sa.String(length=2048), nullable=False, index=True),
            sa.Column('target_method', sa.String(length=10), nullable=False, server_default='GET'),
            sa.Column('relationship_type', sa.String(length=32), nullable=False, server_default='PRODUCES_PARAM', index=True),
            sa.Column('parameter_mapping_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 8. authorization_observations
    if 'authorization_observations' not in existing_tables:
        op.create_table(
            'authorization_observations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('endpoint', sa.String(length=2048), nullable=False, index=True),
            sa.Column('http_method', sa.String(length=10), nullable=False, server_default='GET'),
            sa.Column('resource_id', sa.String(length=255), nullable=True, index=True),
            sa.Column('context_a', sa.String(length=32), nullable=False),
            sa.Column('status_a', sa.Integer(), nullable=False),
            sa.Column('context_b', sa.String(length=32), nullable=False),
            sa.Column('status_b', sa.Integer(), nullable=False),
            sa.Column('observation_type', sa.String(length=64), nullable=False, index=True),
            sa.Column('confidence', sa.String(length=20), nullable=False, server_default='MEDIUM'),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )

    # 9. workflow_observations
    if 'workflow_observations' not in existing_tables:
        op.create_table(
            'workflow_observations',
            sa.Column('id', sa.String(length=36), primary_key=True),
            sa.Column('project_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('application_id', sa.String(length=36), nullable=False, index=True),
            sa.Column('workflow_name', sa.String(length=128), nullable=False, index=True),
            sa.Column('step_sequence_json', sa.Text(), nullable=False, server_default='[]'),
            sa.Column('transition_state', sa.String(length=64), nullable=False, server_default='VALID'),
            sa.Column('is_anomaly', sa.Boolean(), nullable=False, server_default=sa.text('0')),
            sa.Column('anomaly_type', sa.String(length=64), nullable=True, index=True),
            sa.Column('evidence_json', sa.Text(), nullable=False, server_default='{}'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        )


def downgrade() -> None:
    op.drop_table('workflow_observations')
    op.drop_table('authorization_observations')
    op.drop_table('endpoint_relationships')
    op.drop_table('resource_relationships')
    op.drop_table('app_authentication_contexts')
    op.drop_table('api_operations')
    op.drop_table('api_specifications')
    op.drop_table('application_assets')
    op.drop_table('applications')

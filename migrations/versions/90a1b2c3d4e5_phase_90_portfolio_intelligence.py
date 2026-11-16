"""Phase 90: Portfolio-Wide Security Posture Intelligence, Assurance Forecasting & Strategic Exposure Analytics.

Revision ID: 90a1b2c3d4e5
Revises: f5a6b1c2d3e4
Create Date: 2026-09-16 21:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '90a1b2c3d4e5'
down_revision = 'f5a6b1c2d3e4'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. portfolios
    if 'portfolios' not in existing_tables:
        op.create_table(
            'portfolios',
            sa.Column('portfolio_id', sa.String(64), primary_key=True),
            sa.Column('name', sa.String(255), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('authorized_projects', sa.JSON(), nullable=False),
            sa.Column('policy', sa.JSON(), nullable=True),
            sa.Column('owner', sa.String(255), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_portfolios_status', 'portfolios', ['status'])
        op.create_index('ix_portfolios_created_at', 'portfolios', ['created_at'])

    # 2. portfolio_memberships
    if 'portfolio_memberships' not in existing_tables:
        op.create_table(
            'portfolio_memberships',
            sa.Column('membership_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('scope', sa.JSON(), nullable=True),
            sa.Column('status', sa.String(32), nullable=False, server_default='ACTIVE'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index('ix_portfolio_memberships_portfolio_id', 'portfolio_memberships', ['portfolio_id'])
        op.create_index('ix_portfolio_memberships_project_id', 'portfolio_memberships', ['project_id'])
        op.create_index('ix_portfolio_memberships_unique', 'portfolio_memberships', ['portfolio_id', 'project_id'], unique=True)

    # 3. portfolio_policies
    if 'portfolio_policies' not in existing_tables:
        op.create_table(
            'portfolio_policies',
            sa.Column('policy_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('freshness_thresholds', sa.JSON(), nullable=False),
            sa.Column('control_requirements', sa.JSON(), nullable=False),
            sa.Column('validation_windows', sa.JSON(), nullable=False),
            sa.Column('approval_requirements', sa.JSON(), nullable=False),
            sa.Column('exception_policies', sa.JSON(), nullable=False),
            sa.Column('analytics_configuration', sa.JSON(), nullable=False),
            sa.Column('forecast_windows', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_portfolio_policies_portfolio_ver', 'portfolio_policies', ['portfolio_id', 'version'])

    # 4. portfolio_security_states
    if 'portfolio_security_states' not in existing_tables:
        op.create_table(
            'portfolio_security_states',
            sa.Column('state_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('projects_observed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('assets_observed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('controls_observed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('exposures_observed', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('assurance_state', sa.JSON(), nullable=False),
            sa.Column('debt_state', sa.JSON(), nullable=False),
            sa.Column('change_state', sa.JSON(), nullable=False),
            sa.Column('evidence_freshness', sa.JSON(), nullable=False),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('dimensions', sa.JSON(), nullable=False),
        )
        op.create_index('ix_portfolio_security_states_portfolio_ts', 'portfolio_security_states', ['portfolio_id', 'timestamp'])

    # 5. portfolio_analytics
    if 'portfolio_analytics' not in existing_tables:
        op.create_table(
            'portfolio_analytics',
            sa.Column('analytics_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('calculation_version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('policy_version', sa.String(32), nullable=False, server_default='1.0.0'),
            sa.Column('posture_summary', sa.JSON(), nullable=False),
            sa.Column('trends_summary', sa.JSON(), nullable=False),
            sa.Column('regressions_summary', sa.JSON(), nullable=False),
            sa.Column('exposure_persistence_summary', sa.JSON(), nullable=False),
            sa.Column('debt_summary', sa.JSON(), nullable=False),
            sa.Column('unknown_surface_summary', sa.JSON(), nullable=False),
            sa.Column('validation_demand_summary', sa.JSON(), nullable=False),
            sa.Column('heatmap_matrix', sa.JSON(), nullable=False),
        )
        op.create_index('ix_portfolio_analytics_portfolio_ts', 'portfolio_analytics', ['portfolio_id', 'timestamp'])

    # 6. security_trends
    if 'security_trends' not in existing_tables:
        op.create_table(
            'security_trends',
            sa.Column('trend_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=True),
            sa.Column('dimension', sa.String(64), nullable=False),
            sa.Column('trend_state', sa.String(32), nullable=False),
            sa.Column('time_window', sa.String(32), nullable=False),
            sa.Column('sample_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('baseline', sa.String(64), nullable=False),
            sa.Column('current_value', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('baseline_value', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('percent_change', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('details', sa.JSON(), nullable=False),
            sa.Column('calculated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_security_trends_lookup', 'security_trends', ['portfolio_id', 'dimension', 'time_window'])

    # 7. regression_patterns
    if 'regression_patterns' not in existing_tables:
        op.create_table(
            'regression_patterns',
            sa.Column('pattern_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('control_id', sa.String(255), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('project_id', sa.String(64), nullable=True),
            sa.Column('observations', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('frequency', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('intervals', sa.JSON(), nullable=False),
            sa.Column('associated_changes', sa.JSON(), nullable=False),
            sa.Column('associated_evidence', sa.JSON(), nullable=False),
            sa.Column('confidence', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('classification', sa.String(64), nullable=False, server_default='UNKNOWN'),
            sa.Column('pattern_type', sa.String(64), nullable=False, server_default='UNCONFIRMED_PATTERN'),
            sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_regression_patterns_control', 'regression_patterns', ['portfolio_id', 'control_id'])

    # 8. exposure_lifecycles
    if 'exposure_lifecycles' not in existing_tables:
        op.create_table(
            'exposure_lifecycles',
            sa.Column('lifecycle_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('exposure_id', sa.String(255), nullable=False),
            sa.Column('exposure_class', sa.String(255), nullable=False),
            sa.Column('current_state', sa.String(32), nullable=False, server_default='NEW'),
            sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('last_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('observation_count', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('validation_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('reappearance_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('time_to_reappearance', sa.Float(), nullable=True),
            sa.Column('state_history', sa.JSON(), nullable=False),
            sa.Column('details', sa.JSON(), nullable=True),
        )
        op.create_index('ix_exposure_lifecycles_lookup', 'exposure_lifecycles', ['portfolio_id', 'project_id', 'exposure_id'])

    # 9. security_forecasts
    if 'security_forecasts' not in existing_tables:
        op.create_table(
            'security_forecasts',
            sa.Column('forecast_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('epistemic_label', sa.String(32), nullable=False, server_default='PROJECTED'),
            sa.Column('forecast_type', sa.String(64), nullable=False),
            sa.Column('horizon', sa.String(32), nullable=False),
            sa.Column('confidence', sa.String(32), nullable=False),
            sa.Column('target_date', sa.DateTime(timezone=True), nullable=False),
            sa.Column('projected_state', sa.JSON(), nullable=False),
            sa.Column('explainability', sa.JSON(), nullable=False),
            sa.Column('capacity_warning', sa.Boolean(), nullable=False, server_default='0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_security_forecasts_lookup', 'security_forecasts', ['portfolio_id', 'forecast_type', 'target_date'])

    # 10. forecast_evaluations
    if 'forecast_evaluations' not in existing_tables:
        op.create_table(
            'forecast_evaluations',
            sa.Column('evaluation_id', sa.String(64), primary_key=True),
            sa.Column('forecast_id', sa.String(64), sa.ForeignKey('security_forecasts.forecast_id', ondelete='CASCADE'), nullable=False),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('evaluation_window', sa.String(64), nullable=False),
            sa.Column('sample_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('prediction_type', sa.String(64), nullable=False),
            sa.Column('observed_outcomes', sa.JSON(), nullable=False),
            sa.Column('forecast_accuracy', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('false_prediction', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('missed_event', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_forecast_evaluations_forecast', 'forecast_evaluations', ['forecast_id'])

    # 11. portfolio_events
    if 'portfolio_events' not in existing_tables:
        op.create_table(
            'portfolio_events',
            sa.Column('event_id', sa.String(64), primary_key=True),
            sa.Column('portfolio_id', sa.String(64), sa.ForeignKey('portfolios.portfolio_id', ondelete='CASCADE'), nullable=False),
            sa.Column('project_id', sa.String(64), nullable=True),
            sa.Column('event_type', sa.String(64), nullable=False),
            sa.Column('correlation_type', sa.String(64), nullable=False, server_default='UNKNOWN'),
            sa.Column('payload', sa.JSON(), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_portfolio_events_type_ts', 'portfolio_events', ['portfolio_id', 'event_type', 'timestamp'])


def downgrade() -> None:
    op.drop_table('portfolio_events')
    op.drop_table('forecast_evaluations')
    op.drop_table('security_forecasts')
    op.drop_table('exposure_lifecycles')
    op.drop_table('regression_patterns')
    op.drop_table('security_trends')
    op.drop_table('portfolio_analytics')
    op.drop_table('portfolio_security_states')
    op.drop_table('portfolio_policies')
    op.drop_table('portfolio_memberships')
    op.drop_table('portfolios')

"""Phase 100: Continuous Assurance Intelligence, Recovery Optimization & Predictive Trust Evolution (CAI-RO-PTE).

Revision ID: 100a1b2c3d4e5
Revises: 99a1b2c3d4e5
Create Date: 2026-09-19 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '100a1b2c3d4e5'
down_revision = '99a1b2c3d4e5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = inspector.get_table_names()

    # 1. assurance_intelligence_states
    if 'assurance_intelligence_states' not in existing_tables:
        op.create_table(
            'assurance_intelligence_states',
            sa.Column('intelligence_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('current_state', sa.String(32), nullable=False),
            sa.Column('previous_state', sa.String(32), nullable=False),
            sa.Column('stability_classification', sa.String(32), nullable=False),
            sa.Column('stability_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('mttd_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mttr_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mtts_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('disruption_frequency', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('correlation_cluster_id', sa.String(64), nullable=True),
            sa.Column('factors', sa.JSON(), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_intel_proj_assur', 'assurance_intelligence_states', ['project_id', 'assurance_id'])
        op.create_index('ix_assur_intel_state', 'assurance_intelligence_states', ['current_state'])

    # 2. assurance_intelligence_snapshots
    if 'assurance_intelligence_snapshots' not in existing_tables:
        op.create_table(
            'assurance_intelligence_snapshots',
            sa.Column('snapshot_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('environment_id', sa.String(64), nullable=True),
            sa.Column('total_claims', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('stable_claims', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('degraded_claims', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('recovering_claims', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('average_stability_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('mean_mttd_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_mttr_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_mtts_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('cryptographic_hash', sa.String(128), nullable=False),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_intel_snap_proj', 'assurance_intelligence_snapshots', ['project_id'])

    # 3. assurance_intelligence_factors
    if 'assurance_intelligence_factors' not in existing_tables:
        op.create_table(
            'assurance_intelligence_factors',
            sa.Column('factor_id', sa.String(64), primary_key=True),
            sa.Column('intelligence_id', sa.String(64), nullable=False),
            sa.Column('factor_type', sa.String(64), nullable=False),
            sa.Column('impact_weight', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('details', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_intel_fact_intel', 'assurance_intelligence_factors', ['intelligence_id'])

    # 4. assurance_stability_windows
    if 'assurance_stability_windows' not in existing_tables:
        op.create_table(
            'assurance_stability_windows',
            sa.Column('window_id', sa.String(64), primary_key=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('classification', sa.String(32), nullable=False),
            sa.Column('start_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('end_time', sa.DateTime(timezone=True), nullable=True),
            sa.Column('duration_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('volatility_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('drift_magnitude', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('flapping_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('is_settled', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_stab_win_assur', 'assurance_stability_windows', ['assurance_id'])

    # 5. assurance_transitions
    if 'assurance_transitions' not in existing_tables:
        op.create_table(
            'assurance_transitions',
            sa.Column('transition_id', sa.String(64), primary_key=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('from_state', sa.String(32), nullable=False),
            sa.Column('to_state', sa.String(32), nullable=False),
            sa.Column('trigger_event', sa.String(64), nullable=False),
            sa.Column('causality_type', sa.String(64), nullable=False),
            sa.Column('evidence_chain', sa.JSON(), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_trans_assur', 'assurance_transitions', ['assurance_id'])

    # 6. assurance_predictions
    if 'assurance_predictions' not in existing_tables:
        op.create_table(
            'assurance_predictions',
            sa.Column('prediction_id', sa.String(64), primary_key=True),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('horizon', sa.String(32), nullable=False),
            sa.Column('predicted_state', sa.String(32), nullable=False),
            sa.Column('probability', sa.Float(), nullable=False),
            sa.Column('confidence_lower', sa.Float(), nullable=False),
            sa.Column('confidence_upper', sa.Float(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='PROJECTED'),
            sa.Column('data_cutoff_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('prediction_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('target_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('features', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_pred_assur', 'assurance_predictions', ['assurance_id'])
        op.create_index('ix_assur_pred_horizon', 'assurance_predictions', ['horizon'])
        op.create_index('ix_assur_pred_status', 'assurance_predictions', ['status'])

    # 7. assurance_prediction_features
    if 'assurance_prediction_features' not in existing_tables:
        op.create_table(
            'assurance_prediction_features',
            sa.Column('feature_id', sa.String(64), primary_key=True),
            sa.Column('prediction_id', sa.String(64), nullable=False),
            sa.Column('feature_name', sa.String(64), nullable=False),
            sa.Column('feature_value', sa.Float(), nullable=False),
            sa.Column('importance_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_pred_feat_pred', 'assurance_prediction_features', ['prediction_id'])

    # 8. assurance_prediction_evaluations
    if 'assurance_prediction_evaluations' not in existing_tables:
        op.create_table(
            'assurance_prediction_evaluations',
            sa.Column('evaluation_id', sa.String(64), primary_key=True),
            sa.Column('prediction_id', sa.String(64), nullable=False),
            sa.Column('observed_state', sa.String(32), nullable=False),
            sa.Column('brier_score', sa.Float(), nullable=False),
            sa.Column('calibration_error', sa.Float(), nullable=False),
            sa.Column('is_accurate', sa.Boolean(), nullable=False),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_pred_eval_pred', 'assurance_prediction_evaluations', ['prediction_id'])

    # 9. preventive_assurance_opportunities
    if 'preventive_assurance_opportunities' not in existing_tables:
        op.create_table(
            'preventive_assurance_opportunities',
            sa.Column('opportunity_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('opportunity_type', sa.String(64), nullable=False),
            sa.Column('priority_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('risk_reduction_potential', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('estimated_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('recommended_action', sa.Text(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='DISCOVERED'),
            sa.Column('discovered_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_prev_assur_opp_proj', 'preventive_assurance_opportunities', ['project_id', 'assurance_id'])
        op.create_index('ix_prev_assur_opp_status', 'preventive_assurance_opportunities', ['status'])

    # 10. recovery_strategies
    if 'recovery_strategies' not in existing_tables:
        op.create_table(
            'recovery_strategies',
            sa.Column('strategy_id', sa.String(64), primary_key=True),
            sa.Column('name', sa.String(128), nullable=False),
            sa.Column('strategy_type', sa.String(64), nullable=False),
            sa.Column('description', sa.Text(), nullable=True),
            sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_recov_strat_type', 'recovery_strategies', ['strategy_type'])

    # 11. recovery_strategy_versions
    if 'recovery_strategy_versions' not in existing_tables:
        op.create_table(
            'recovery_strategy_versions',
            sa.Column('version_id', sa.String(64), primary_key=True),
            sa.Column('strategy_id', sa.String(64), nullable=False),
            sa.Column('version_number', sa.Integer(), nullable=False),
            sa.Column('parameters', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_recov_strat_vers_strat', 'recovery_strategy_versions', ['strategy_id'])

    # 12. recovery_strategy_contexts
    if 'recovery_strategy_contexts' not in existing_tables:
        op.create_table(
            'recovery_strategy_contexts',
            sa.Column('context_id', sa.String(64), primary_key=True),
            sa.Column('topology_depth', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('blast_radius_size', sa.Integer(), nullable=False, server_default='1'),
            sa.Column('change_type', sa.String(64), nullable=False),
            sa.Column('governance_tier', sa.String(32), nullable=False, server_default='TIER_2'),
            sa.Column('cost_sensitivity', sa.Float(), nullable=False, server_default='0.5'),
            sa.Column('attributes', sa.JSON(), nullable=True),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    # 13. recovery_strategy_outcomes
    if 'recovery_strategy_outcomes' not in existing_tables:
        op.create_table(
            'recovery_strategy_outcomes',
            sa.Column('outcome_id', sa.String(64), primary_key=True),
            sa.Column('strategy_id', sa.String(64), nullable=False),
            sa.Column('context_id', sa.String(64), nullable=True),
            sa.Column('recovery_plan_id', sa.String(64), nullable=True),
            sa.Column('outcome_state', sa.String(32), nullable=False),
            sa.Column('execution_duration_seconds', sa.Float(), nullable=False),
            sa.Column('total_cost', sa.Float(), nullable=False),
            sa.Column('restored_claims_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('residual_risk_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_recov_strat_out_strat', 'recovery_strategy_outcomes', ['strategy_id'])

    # 14. recovery_strategy_effectiveness
    if 'recovery_strategy_effectiveness' not in existing_tables:
        op.create_table(
            'recovery_strategy_effectiveness',
            sa.Column('effectiveness_id', sa.String(64), primary_key=True),
            sa.Column('strategy_id', sa.String(64), nullable=False),
            sa.Column('sample_size', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('success_rate', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_duration_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_cost', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('mean_information_gain', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('cost_per_restored_claim', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_recov_strat_eff_strat', 'recovery_strategy_effectiveness', ['strategy_id'])

    # 15. recovery_strategy_recommendations
    if 'recovery_strategy_recommendations' not in existing_tables:
        op.create_table(
            'recovery_strategy_recommendations',
            sa.Column('recommendation_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('strategy_id', sa.String(64), nullable=False),
            sa.Column('score', sa.Float(), nullable=False),
            sa.Column('estimated_duration_seconds', sa.Float(), nullable=False),
            sa.Column('estimated_cost', sa.Float(), nullable=False),
            sa.Column('rationale', sa.Text(), nullable=False),
            sa.Column('is_advisory', sa.Boolean(), nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_recov_strat_rec_proj', 'recovery_strategy_recommendations', ['project_id', 'assurance_id'])

    # 16. trust_evolution
    if 'trust_evolution' not in existing_tables:
        op.create_table(
            'trust_evolution',
            sa.Column('evolution_id', sa.String(64), primary_key=True),
            sa.Column('trust_boundary_id', sa.String(64), nullable=False),
            sa.Column('current_trust_state', sa.String(32), nullable=False),
            sa.Column('trust_health_score', sa.Float(), nullable=False, server_default='1.0'),
            sa.Column('degradation_velocity', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('boundary_crossing_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_evol_boundary', 'trust_evolution', ['trust_boundary_id'])

    # 17. trust_transitions
    if 'trust_transitions' not in existing_tables:
        op.create_table(
            'trust_transitions',
            sa.Column('transition_id', sa.String(64), primary_key=True),
            sa.Column('trust_boundary_id', sa.String(64), nullable=False),
            sa.Column('from_state', sa.String(32), nullable=False),
            sa.Column('to_state', sa.String(32), nullable=False),
            sa.Column('trigger_type', sa.String(64), nullable=False),
            sa.Column('evidence', sa.JSON(), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_trans_boundary', 'trust_transitions', ['trust_boundary_id'])

    # 18. trust_stability_windows
    if 'trust_stability_windows' not in existing_tables:
        op.create_table(
            'trust_stability_windows',
            sa.Column('window_id', sa.String(64), primary_key=True),
            sa.Column('trust_boundary_id', sa.String(64), nullable=False),
            sa.Column('classification', sa.String(32), nullable=False),
            sa.Column('start_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('end_time', sa.DateTime(timezone=True), nullable=True),
            sa.Column('duration_seconds', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_stab_win_boundary', 'trust_stability_windows', ['trust_boundary_id'])

    # 19. trust_predictions
    if 'trust_predictions' not in existing_tables:
        op.create_table(
            'trust_predictions',
            sa.Column('prediction_id', sa.String(64), primary_key=True),
            sa.Column('trust_boundary_id', sa.String(64), nullable=False),
            sa.Column('horizon', sa.String(32), nullable=False),
            sa.Column('predicted_state', sa.String(32), nullable=False),
            sa.Column('degradation_probability', sa.Float(), nullable=False),
            sa.Column('status', sa.String(32), nullable=False, server_default='PROJECTED'),
            sa.Column('prediction_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('target_time', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_pred_boundary', 'trust_predictions', ['trust_boundary_id'])

    # 20. trust_prediction_evaluations
    if 'trust_prediction_evaluations' not in existing_tables:
        op.create_table(
            'trust_prediction_evaluations',
            sa.Column('evaluation_id', sa.String(64), primary_key=True),
            sa.Column('prediction_id', sa.String(64), nullable=False),
            sa.Column('observed_state', sa.String(32), nullable=False),
            sa.Column('is_accurate', sa.Boolean(), nullable=False),
            sa.Column('evaluated_at', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_trust_pred_eval_pred', 'trust_prediction_evaluations', ['prediction_id'])

    # 21. recovery_debt_history
    if 'recovery_debt_history' not in existing_tables:
        op.create_table(
            'recovery_debt_history',
            sa.Column('debt_history_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('total_debt_score', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('active_debt_count', sa.Integer(), nullable=False, server_default='0'),
            sa.Column('mean_debt_age_hours', sa.Float(), nullable=False, server_default='0.0'),
            sa.Column('trend_state', sa.String(32), nullable=False, server_default='STABLE'),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_recov_debt_hist_proj', 'recovery_debt_history', ['project_id'])

    # 22. assurance_evolution_events
    if 'assurance_evolution_events' not in existing_tables:
        op.create_table(
            'assurance_evolution_events',
            sa.Column('event_id', sa.String(64), primary_key=True),
            sa.Column('project_id', sa.String(64), nullable=False),
            sa.Column('assurance_id', sa.String(64), nullable=False),
            sa.Column('event_type', sa.String(64), nullable=False),
            sa.Column('payload', sa.JSON(), nullable=True),
            sa.Column('idempotency_key', sa.String(128), nullable=True),
            sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
            sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index('ix_assur_evol_evt_proj', 'assurance_evolution_events', ['project_id', 'assurance_id'])
        op.create_index('ix_assur_evol_evt_idemp', 'assurance_evolution_events', ['idempotency_key'])


def downgrade() -> None:
    op.drop_table('assurance_evolution_events')
    op.drop_table('recovery_debt_history')
    op.drop_table('trust_prediction_evaluations')
    op.drop_table('trust_predictions')
    op.drop_table('trust_stability_windows')
    op.drop_table('trust_transitions')
    op.drop_table('trust_evolution')
    op.drop_table('recovery_strategy_recommendations')
    op.drop_table('recovery_strategy_effectiveness')
    op.drop_table('recovery_strategy_outcomes')
    op.drop_table('recovery_strategy_contexts')
    op.drop_table('recovery_strategy_versions')
    op.drop_table('recovery_strategies')
    op.drop_table('preventive_assurance_opportunities')
    op.drop_table('assurance_prediction_evaluations')
    op.drop_table('assurance_prediction_features')
    op.drop_table('assurance_predictions')
    op.drop_table('assurance_transitions')
    op.drop_table('assurance_stability_windows')
    op.drop_table('assurance_intelligence_factors')
    op.drop_table('assurance_intelligence_snapshots')
    op.drop_table('assurance_intelligence_states')

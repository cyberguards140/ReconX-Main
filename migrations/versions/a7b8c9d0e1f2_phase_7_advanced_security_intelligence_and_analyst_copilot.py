"""phase_7_advanced_security_intelligence_and_analyst_copilot

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-09-06 14:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. security_insights
    if "security_insights" not in tables:
        op.create_table(
            "security_insights",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("type", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("relationships_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="INFO"),
            sa.Column("impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("reasoning_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_insights_project_id", "security_insights", ["project_id"])
        op.create_index("ix_security_insights_type", "security_insights", ["type"])
        op.create_index("ix_security_insights_confidence", "security_insights", ["confidence"])
        op.create_index("ix_security_insights_severity", "security_insights", ["severity"])
        op.create_index("ix_security_insights_status", "security_insights", ["status"])

    # 2. security_hypotheses
    if "security_hypotheses" not in tables:
        op.create_table(
            "security_hypotheses",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("hypothesis", sa.Text(), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("evidence_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("recommended_validation", sa.Text(), nullable=False, server_default=""),
            sa.Column("required_approval", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_hypotheses_project_id", "security_hypotheses", ["project_id"])
        op.create_index("ix_security_hypotheses_confidence", "security_hypotheses", ["confidence"])
        op.create_index("ix_security_hypotheses_required_approval", "security_hypotheses", ["required_approval"])
        op.create_index("ix_security_hypotheses_status", "security_hypotheses", ["status"])

    # 3. investigations
    if "investigations" not in tables:
        op.create_table(
            "investigations",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("objective", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
            sa.Column("priority", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("created_by", sa.String(length=64), nullable=True),
            sa.Column("hypothesis_id", sa.String(length=36), nullable=True),
            sa.Column("plan_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("timeline_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_investigations_project_id", "investigations", ["project_id"])
        op.create_index("ix_investigations_status", "investigations", ["status"])
        op.create_index("ix_investigations_priority", "investigations", ["priority"])

    # 4. investigation_entries
    if "investigation_entries" not in tables:
        op.create_table(
            "investigation_entries",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "investigation_id",
                sa.String(length=36),
                sa.ForeignKey("investigations.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("entry_type", sa.String(length=32), nullable=False, server_default="NOTE"),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("author", sa.String(length=64), nullable=True),
            sa.Column("linked_entities_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("evidence_refs_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_investigation_entries_investigation_id", "investigation_entries", ["investigation_id"])
        op.create_index("ix_investigation_entries_entry_type", "investigation_entries", ["entry_type"])

    # 5. evidence_references
    if "evidence_references" not in tables:
        op.create_table(
            "evidence_references",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("source_type", sa.String(length=32), nullable=False),
            sa.Column("source_id", sa.String(length=64), nullable=False),
            sa.Column("excerpt", sa.Text(), nullable=False, server_default=""),
            sa.Column("location", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("hash", sa.String(length=64), nullable=False),
            sa.Column("sanitization_status", sa.String(length=32), nullable=False, server_default="SANITIZED"),
            sa.Column("quality", sa.String(length=20), nullable=False, server_default="MODERATE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_evidence_references_project_id", "evidence_references", ["project_id"])
        op.create_index("ix_evidence_references_source_type", "evidence_references", ["source_type"])
        op.create_index("ix_evidence_references_source_id", "evidence_references", ["source_id"])
        op.create_index("ix_evidence_references_hash", "evidence_references", ["hash"])
        op.create_index("ix_evidence_references_sanitization_status", "evidence_references", ["sanitization_status"])
        op.create_index("ix_evidence_references_quality", "evidence_references", ["quality"])

    # 6. technology_intelligence
    if "technology_intelligence" not in tables:
        op.create_table(
            "technology_intelligence",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("technology", sa.String(length=100), nullable=False),
            sa.Column("version", sa.String(length=50), nullable=True),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("source", sa.String(length=100), nullable=False, server_default="observation"),
            sa.Column("exposure", sa.String(length=50), nullable=False, server_default="PUBLIC"),
            sa.Column("asset_id", sa.String(length=36), nullable=True),
            sa.Column("endpoint_id", sa.String(length=36), nullable=True),
            sa.Column("known_behavior_patterns_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_technology_intelligence_project_id", "technology_intelligence", ["project_id"])
        op.create_index("ix_technology_intelligence_technology", "technology_intelligence", ["technology"])
        op.create_index("ix_technology_intelligence_exposure", "technology_intelligence", ["exposure"])
        op.create_index("ix_technology_intelligence_asset_id", "technology_intelligence", ["asset_id"])
        op.create_index("ix_technology_intelligence_endpoint_id", "technology_intelligence", ["endpoint_id"])
        op.create_index("ix_technology_intelligence_status", "technology_intelligence", ["status"])

    # 7. endpoint_intelligence
    if "endpoint_intelligence" not in tables:
        op.create_table(
            "endpoint_intelligence",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("endpoint_id", sa.String(length=36), nullable=False),
            sa.Column("auth_required", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("content_type", sa.String(length=100), nullable=True),
            sa.Column("sensitive_functionality", sa.String(length=100), nullable=True),
            sa.Column("public_exposure", sa.String(length=50), nullable=False, server_default="PUBLIC"),
            sa.Column("change_frequency", sa.String(length=50), nullable=False, server_default="STATIC"),
            sa.Column("response_behavior_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_endpoint_intelligence_project_id", "endpoint_intelligence", ["project_id"])
        op.create_index("ix_endpoint_intelligence_endpoint_id", "endpoint_intelligence", ["endpoint_id"])
        op.create_index("ix_endpoint_intelligence_auth_required", "endpoint_intelligence", ["auth_required"])
        op.create_index("ix_endpoint_intelligence_sensitive_functionality", "endpoint_intelligence", ["sensitive_functionality"])
        op.create_index("ix_endpoint_intelligence_public_exposure", "endpoint_intelligence", ["public_exposure"])

    # 8. parameter_intelligence
    if "parameter_intelligence" not in tables:
        op.create_table(
            "parameter_intelligence",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("endpoint_id", sa.String(length=36), nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column("location", sa.String(length=32), nullable=False, server_default="QUERY"),
            sa.Column("param_type", sa.String(length=32), nullable=False, server_default="STRING"),
            sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("observed_patterns_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("finding_relationships_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_parameter_intelligence_project_id", "parameter_intelligence", ["project_id"])
        op.create_index("ix_parameter_intelligence_endpoint_id", "parameter_intelligence", ["endpoint_id"])
        op.create_index("ix_parameter_intelligence_name", "parameter_intelligence", ["name"])
        op.create_index("ix_parameter_intelligence_location", "parameter_intelligence", ["location"])
        op.create_index("ix_parameter_intelligence_is_sensitive", "parameter_intelligence", ["is_sensitive"])

    # 9. authentication_contexts
    if "authentication_contexts" not in tables:
        op.create_table(
            "authentication_contexts",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("context_type", sa.String(length=32), nullable=False, server_default="UNAUTHENTICATED"),
            sa.Column("role_name", sa.String(length=64), nullable=True),
            sa.Column("endpoint_id", sa.String(length=36), nullable=True),
            sa.Column("behavior_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_authentication_contexts_project_id", "authentication_contexts", ["project_id"])
        op.create_index("ix_authentication_contexts_context_type", "authentication_contexts", ["context_type"])
        op.create_index("ix_authentication_contexts_endpoint_id", "authentication_contexts", ["endpoint_id"])

    # 10. ai_providers
    if "ai_providers" not in tables:
        op.create_table(
            "ai_providers",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("provider_type", sa.String(length=50), nullable=False, server_default="DETERMINISTIC"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_ai_providers_name", "ai_providers", ["name"], unique=True)
        op.create_index("ix_ai_providers_provider_type", "ai_providers", ["provider_type"])
        op.create_index("ix_ai_providers_is_active", "ai_providers", ["is_active"])

    # 11. ai_models
    if "ai_models" not in tables:
        op.create_table(
            "ai_models",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "provider_id",
                sa.String(length=36),
                sa.ForeignKey("ai_providers.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("model_id", sa.String(length=100), nullable=False),
            sa.Column("context_window", sa.Integer(), nullable=False, server_default="8192"),
            sa.Column("max_tokens", sa.Integer(), nullable=False, server_default="2048"),
            sa.Column("cost_per_1k_input", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("cost_per_1k_output", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("is_default", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_ai_models_provider_id", "ai_models", ["provider_id"])
        op.create_index("ix_ai_models_model_id", "ai_models", ["model_id"])
        op.create_index("ix_ai_models_is_default", "ai_models", ["is_default"])

    # 12. ai_requests
    if "ai_requests" not in tables:
        op.create_table(
            "ai_requests",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("user_id", sa.String(length=36), nullable=True),
            sa.Column("provider", sa.String(length=50), nullable=False),
            sa.Column("model", sa.String(length=100), nullable=False),
            sa.Column("prompt_classification", sa.String(length=50), nullable=False, server_default="GENERAL"),
            sa.Column("redaction_applied", sa.Boolean(), nullable=False, server_default="1"),
            sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("latency_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("validation_status", sa.String(length=32), nullable=False, server_default="VALID"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_ai_requests_project_id", "ai_requests", ["project_id"])
        op.create_index("ix_ai_requests_user_id", "ai_requests", ["user_id"])
        op.create_index("ix_ai_requests_prompt_classification", "ai_requests", ["prompt_classification"])
        op.create_index("ix_ai_requests_validation_status", "ai_requests", ["validation_status"])

    # 13. ai_usage
    if "ai_usage" not in tables:
        op.create_table(
            "ai_usage",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("period_date", sa.String(length=10), nullable=False),
            sa.Column("total_requests", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_cost", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_ai_usage_project_id", "ai_usage", ["project_id"])
        op.create_index("ix_ai_usage_period_date", "ai_usage", ["period_date"])

    # 14. ai_audit_events
    if "ai_audit_events" not in tables:
        op.create_table(
            "ai_audit_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("actor_id", sa.String(length=36), nullable=True),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_ai_audit_events_project_id", "ai_audit_events", ["project_id"])
        op.create_index("ix_ai_audit_events_event_type", "ai_audit_events", ["event_type"])

    # 15. security_queries
    if "security_queries" not in tables:
        op.create_table(
            "security_queries",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("natural_query", sa.Text(), nullable=False),
            sa.Column("structured_query_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("execution_status", sa.String(length=32), nullable=False, server_default="SUCCESS"),
            sa.Column("result_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_security_queries_project_id", "security_queries", ["project_id"])
        op.create_index("ix_security_queries_execution_status", "security_queries", ["execution_status"])

    # 16. copilot_sessions
    if "copilot_sessions" not in tables:
        op.create_table(
            "copilot_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("user_id", sa.String(length=36), nullable=True),
            sa.Column("title", sa.String(length=255), nullable=False, server_default="New Copilot Session"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_copilot_sessions_project_id", "copilot_sessions", ["project_id"])
        op.create_index("ix_copilot_sessions_user_id", "copilot_sessions", ["user_id"])

    # 17. copilot_messages
    if "copilot_messages" not in tables:
        op.create_table(
            "copilot_messages",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "session_id",
                sa.String(length=36),
                sa.ForeignKey("copilot_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("evidence_references_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("suggested_actions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("tokens_used", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_copilot_messages_session_id", "copilot_messages", ["session_id"])

    # 18. program_policies
    if "program_policies" not in tables:
        op.create_table(
            "program_policies",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("policy_name", sa.String(length=255), nullable=False),
            sa.Column("allowed_domains_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("excluded_domains_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("allowed_paths_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("excluded_paths_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("testing_methods_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("rate_limits_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("automation_rules_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("special_restrictions_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_program_policies_project_id", "program_policies", ["project_id"])


def downgrade() -> None:
    op.drop_table("program_policies")
    op.drop_table("copilot_messages")
    op.drop_table("copilot_sessions")
    op.drop_table("security_queries")
    op.drop_table("ai_audit_events")
    op.drop_table("ai_usage")
    op.drop_table("ai_requests")
    op.drop_table("ai_models")
    op.drop_table("ai_providers")
    op.drop_table("authentication_contexts")
    op.drop_table("parameter_intelligence")
    op.drop_table("endpoint_intelligence")
    op.drop_table("technology_intelligence")
    op.drop_table("evidence_references")
    op.drop_table("investigation_entries")
    op.drop_table("investigations")
    op.drop_table("security_hypotheses")
    op.drop_table("security_insights")

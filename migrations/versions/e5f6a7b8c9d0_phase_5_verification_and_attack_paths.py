"""phase_5_verification_and_attack_paths

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-09-06 10:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5f6a7b8c9d0"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. verification_sessions
    if "verification_sessions" not in tables:
        op.create_table(
            "verification_sessions",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "analysis_id",
                sa.String(length=36),
                sa.ForeignKey("analysis_sessions.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("profile", sa.String(length=32), nullable=False, server_default="SAFE_ACTIVE"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="CREATED"),
            sa.Column("dry_run", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("policy_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("candidates_total", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("plans_total", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("verified_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("confirmed_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("inconclusive_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("rejected_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("blocked_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("requests_sent", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("summary_json", sa.Text(), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_verification_sessions_project_id", "verification_sessions", ["project_id"]
        )
        op.create_index(
            "ix_verification_sessions_analysis_id", "verification_sessions", ["analysis_id"]
        )
        op.create_index("ix_verification_sessions_status", "verification_sessions", ["status"])

    # 2. verification_plans
    if "verification_plans" not in tables:
        op.create_table(
            "verification_plans",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "session_id",
                sa.String(length=36),
                sa.ForeignKey("verification_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "candidate_id",
                sa.String(length=36),
                sa.ForeignKey("security_candidates.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("rule_id", sa.String(length=100), nullable=False),
            sa.Column("verification_type", sa.String(length=50), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False, server_default="PLANNED"),
            sa.Column(
                "approval_status", sa.String(length=30), nullable=False, server_default="AUTO_ALLOWED"
            ),
            sa.Column("risk_level", sa.String(length=20), nullable=False, server_default="LOW"),
            sa.Column("estimated_requests", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("required_requests_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("expected_observation", sa.Text(), nullable=False, server_default=""),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("auth_requirements_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_verification_plans_project_id", "verification_plans", ["project_id"])
        op.create_index("ix_verification_plans_session_id", "verification_plans", ["session_id"])
        op.create_index("ix_verification_plans_candidate_id", "verification_plans", ["candidate_id"])
        op.create_index("ix_verification_plans_rule_id", "verification_plans", ["rule_id"])
        op.create_index("ix_verification_plans_status", "verification_plans", ["status"])
        op.create_index(
            "ix_verification_plans_approval_status", "verification_plans", ["approval_status"]
        )

    # 3. verification_requests
    if "verification_requests" not in tables:
        op.create_table(
            "verification_requests",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "plan_id",
                sa.String(length=36),
                sa.ForeignKey("verification_plans.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("candidate_id", sa.String(length=36), nullable=True),
            sa.Column("step_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("request_id", sa.String(length=64), nullable=False),
            sa.Column("origin", sa.String(length=2048), nullable=False),
            sa.Column("method", sa.String(length=16), nullable=False, server_default="GET"),
            sa.Column("path", sa.String(length=2048), nullable=False),
            sa.Column("query_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("headers_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("body", sa.Text(), nullable=True),
            sa.Column("auth_context_id", sa.String(length=100), nullable=True),
            sa.Column("verification_type", sa.String(length=50), nullable=False),
            sa.Column("is_baseline", sa.Boolean(), nullable=False, server_default=sa.text("0")),
            sa.Column("mutation_type", sa.String(length=50), nullable=False, server_default="NONE"),
            sa.Column("expected_behavior", sa.Text(), nullable=False, server_default=""),
            sa.Column("stop_conditions_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_verification_requests_project_id", "verification_requests", ["project_id"]
        )
        op.create_index("ix_verification_requests_plan_id", "verification_requests", ["plan_id"])
        op.create_index(
            "ix_verification_requests_candidate_id", "verification_requests", ["candidate_id"]
        )
        op.create_index(
            "ix_verification_requests_request_id", "verification_requests", ["request_id"]
        )

    # 4. verification_results
    if "verification_results" not in tables:
        op.create_table(
            "verification_results",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "plan_id",
                sa.String(length=36),
                sa.ForeignKey("verification_plans.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "request_id",
                sa.String(length=36),
                sa.ForeignKey("verification_requests.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("response_status", sa.Integer(), nullable=True),
            sa.Column("response_headers_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("response_body_sample", sa.Text(), nullable=True),
            sa.Column("response_size", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("elapsed_ms", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("diff_summary_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("outcome", sa.String(length=30), nullable=False, server_default="INCONCLUSIVE"),
            sa.Column("evidence_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_verification_results_project_id", "verification_results", ["project_id"])
        op.create_index("ix_verification_results_plan_id", "verification_results", ["plan_id"])
        op.create_index("ix_verification_results_request_id", "verification_results", ["request_id"])
        op.create_index("ix_verification_results_outcome", "verification_results", ["outcome"])

    # 5. verification_approvals
    if "verification_approvals" not in tables:
        op.create_table(
            "verification_approvals",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "plan_id",
                sa.String(length=36),
                sa.ForeignKey("verification_plans.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("candidate_id", sa.String(length=36), nullable=True),
            sa.Column(
                "operator_id",
                sa.String(length=36),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("status", sa.String(length=30), nullable=False, server_default="PENDING"),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("scope_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_verification_approvals_project_id", "verification_approvals", ["project_id"]
        )
        op.create_index("ix_verification_approvals_plan_id", "verification_approvals", ["plan_id"])
        op.create_index("ix_verification_approvals_status", "verification_approvals", ["status"])

    # 6. security_relationships
    if "security_relationships" not in tables:
        op.create_table(
            "security_relationships",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("source_type", sa.String(length=50), nullable=False),
            sa.Column("source_id", sa.String(length=64), nullable=False),
            sa.Column("target_type", sa.String(length=50), nullable=False),
            sa.Column("target_id", sa.String(length=64), nullable=False),
            sa.Column("relationship_type", sa.String(length=50), nullable=False),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("evidence_id", sa.String(length=36), nullable=True),
            sa.Column("provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_security_relationships_project_id", "security_relationships", ["project_id"]
        )
        op.create_index(
            "ix_security_relationships_source",
            "security_relationships",
            ["source_type", "source_id"],
        )
        op.create_index(
            "ix_security_relationships_target",
            "security_relationships",
            ["target_type", "target_id"],
        )
        op.create_index(
            "ix_security_relationships_type", "security_relationships", ["relationship_type"]
        )

    # 7. attack_paths
    if "attack_paths" not in tables:
        op.create_table(
            "attack_paths",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("session_id", sa.String(length=36), nullable=True),
            sa.Column("fingerprint", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("entry_point", sa.String(length=2048), nullable=False),
            sa.Column("target_impact", sa.Text(), nullable=False, server_default=""),
            sa.Column("severity", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("status", sa.String(length=30), nullable=False, server_default="CANDIDATE"),
            sa.Column("risk_score", sa.Float(), nullable=False, server_default="0.0"),
            sa.Column("priority_rank", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_attack_paths_project_id", "attack_paths", ["project_id"])
        op.create_index("ix_attack_paths_fingerprint", "attack_paths", ["fingerprint"])
        op.create_index("ix_attack_paths_status", "attack_paths", ["status"])
        op.create_index("ix_attack_paths_severity", "attack_paths", ["severity"])
        op.create_index("ix_attack_paths_risk_score", "attack_paths", ["risk_score"])

    # 8. attack_path_nodes
    if "attack_path_nodes" not in tables:
        op.create_table(
            "attack_path_nodes",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "path_id",
                sa.String(length=36),
                sa.ForeignKey("attack_paths.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("node_type", sa.String(length=50), nullable=False),
            sa.Column("entity_id", sa.String(length=64), nullable=False),
            sa.Column("label", sa.String(length=255), nullable=False),
            sa.Column("step_order", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_attack_path_nodes_project_id", "attack_path_nodes", ["project_id"])
        op.create_index("ix_attack_path_nodes_path_id", "attack_path_nodes", ["path_id"])
        op.create_index("ix_attack_path_nodes_node_type", "attack_path_nodes", ["node_type"])
        op.create_index("ix_attack_path_nodes_step_order", "attack_path_nodes", ["step_order"])

    # 9. attack_path_edges
    if "attack_path_edges" not in tables:
        op.create_table(
            "attack_path_edges",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "path_id",
                sa.String(length=36),
                sa.ForeignKey("attack_paths.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "source_node_id",
                sa.String(length=36),
                sa.ForeignKey("attack_path_nodes.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "target_node_id",
                sa.String(length=36),
                sa.ForeignKey("attack_path_nodes.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("edge_type", sa.String(length=50), nullable=False),
            sa.Column("evidence_provenance_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("confidence", sa.String(length=20), nullable=False, server_default="MEDIUM"),
            sa.Column("step_order", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_attack_path_edges_project_id", "attack_path_edges", ["project_id"])
        op.create_index("ix_attack_path_edges_path_id", "attack_path_edges", ["path_id"])
        op.create_index("ix_attack_path_edges_source", "attack_path_edges", ["source_node_id"])
        op.create_index("ix_attack_path_edges_target", "attack_path_edges", ["target_node_id"])
        op.create_index("ix_attack_path_edges_type", "attack_path_edges", ["edge_type"])

    # 10. confidence_history
    if "confidence_history" not in tables:
        op.create_table(
            "confidence_history",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("previous_confidence", sa.String(length=20), nullable=False),
            sa.Column("new_confidence", sa.String(length=20), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("evidence_added_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("verification_id", sa.String(length=36), nullable=True),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_confidence_history_project_id", "confidence_history", ["project_id"])
        op.create_index("ix_confidence_history_finding_id", "confidence_history", ["finding_id"])

    # 11. finding_verification_history
    if "finding_verification_history" not in tables:
        op.create_table(
            "finding_verification_history",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column(
                "project_id",
                sa.String(length=36),
                sa.ForeignKey("projects.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "finding_id",
                sa.String(length=36),
                sa.ForeignKey("security_findings.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("attempt_index", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("verification_plan_id", sa.String(length=36), nullable=True),
            sa.Column("verification_type", sa.String(length=50), nullable=False),
            sa.Column("outcome", sa.String(length=30), nullable=False),
            sa.Column("evidence_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("policy_version", sa.String(length=32), nullable=False, server_default="1.0.0"),
            sa.Column("rule_version", sa.String(length=32), nullable=False, server_default="1.0.0"),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(
            "ix_finding_verification_history_project_id",
            "finding_verification_history",
            ["project_id"],
        )
        op.create_index(
            "ix_finding_verification_history_finding_id",
            "finding_verification_history",
            ["finding_id"],
        )


def downgrade() -> None:
    op.drop_table("finding_verification_history")
    op.drop_table("confidence_history")
    op.drop_table("attack_path_edges")
    op.drop_table("attack_path_nodes")
    op.drop_table("attack_paths")
    op.drop_table("security_relationships")
    op.drop_table("verification_approvals")
    op.drop_table("verification_results")
    op.drop_table("verification_requests")
    op.drop_table("verification_plans")
    op.drop_table("verification_sessions")

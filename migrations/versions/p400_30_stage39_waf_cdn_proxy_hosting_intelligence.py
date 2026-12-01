"""Stage 39 — WAF, CDN, Reverse Proxy & Hosting Infrastructure Intelligence Schema.

Revision ID: p400_30
Revises: p400_29
Create Date: 2026-11-28 15:20:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "p400_30"
down_revision = "p400_29"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "infra_intel_sessions",
        sa.Column("session_id", sa.String(length=64), primary_key=True),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("profile", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("ruleset_version", sa.String(length=32), nullable=False),
        sa.Column("total_classifications", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cdn_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("waf_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("proxy_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("hosting_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lb_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("conflict_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("evidence_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("config_json", sa.Text(), nullable=True),
        sa.Column("metrics_json", sa.Text(), nullable=True),
    )
    op.create_index("ix_infra_intel_sessions_target", "infra_intel_sessions", ["target"])

    op.create_table(
        "infra_provider_catalogue",
        sa.Column("provider_id", sa.String(length=128), primary_key=True),
        sa.Column("canonical_name", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("website", sa.String(length=512), nullable=True),
        sa.Column("asns_json", sa.Text(), nullable=True),
        sa.Column("aliases_json", sa.Text(), nullable=True),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "infra_provider_rules",
        sa.Column("rule_id", sa.String(length=128), primary_key=True),
        sa.Column("provider_id", sa.String(length=128), nullable=False),
        sa.Column("provider_name", sa.String(length=256), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("waf_product", sa.String(length=256), nullable=True),
        sa.Column("evidence_source", sa.String(length=64), nullable=False),
        sa.Column("matching_method", sa.String(length=64), nullable=False),
        sa.Column("header_name", sa.String(length=128), nullable=True),
        sa.Column("pattern", sa.Text(), nullable=False),
        sa.Column("confidence_weight", sa.Float(), nullable=False),
        sa.Column("spoofable", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("rule_version", sa.String(length=32), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("documentation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_provider_rules_cat", "infra_provider_rules", ["category"])

    op.create_table(
        "infra_intel_classifications",
        sa.Column("classification_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(length=512), nullable=False),
        sa.Column("application", sa.String(length=512), nullable=True),
        sa.Column("provider_id", sa.String(length=128), nullable=False),
        sa.Column("provider_name", sa.String(length=256), nullable=False),
        sa.Column("product_name", sa.String(length=256), nullable=True),
        sa.Column("infra_role", sa.String(length=64), nullable=False),
        sa.Column("waf_state", sa.String(length=64), nullable=False),
        sa.Column("origin_edge_state", sa.String(length=64), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("confidence_band", sa.String(length=64), nullable=False),
        sa.Column("confidence_explanation", sa.Text(), nullable=True),
        sa.Column("has_conflict", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("is_shared_infra", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("is_false_positive", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("rule_version", sa.String(length=32), nullable=False),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_cls_session_domain", "infra_intel_classifications", ["session_id", "domain"])
    op.create_index("ix_infra_cls_role", "infra_intel_classifications", ["infra_role"])

    op.create_table(
        "infra_intel_evidence",
        sa.Column("evidence_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("classification_id", sa.String(length=64), sa.ForeignKey("infra_intel_classifications.classification_id", ondelete="CASCADE"), nullable=False),
        sa.Column("rule_id", sa.String(length=128), nullable=False),
        sa.Column("rule_version", sa.String(length=32), nullable=False),
        sa.Column("source_stage", sa.String(length=64), nullable=False),
        sa.Column("evidence_source", sa.String(length=64), nullable=False),
        sa.Column("matching_method", sa.String(length=64), nullable=False),
        sa.Column("source_location", sa.Text(), nullable=False),
        sa.Column("matched_pattern", sa.Text(), nullable=False),
        sa.Column("raw_excerpt_redacted", sa.Text(), nullable=True),
        sa.Column("confidence_contribution", sa.Float(), nullable=False),
        sa.Column("is_spoofable", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_ev_session_cls", "infra_intel_evidence", ["session_id", "classification_id"])

    op.create_table(
        "infra_intel_dns_chains",
        sa.Column("chain_rec_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(length=512), nullable=False),
        sa.Column("initial_hostname", sa.String(length=512), nullable=False),
        sa.Column("final_target", sa.String(length=512), nullable=True),
        sa.Column("hop_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("chain_json", sa.Text(), nullable=True),
        sa.Column("nameservers_json", sa.Text(), nullable=True),
        sa.Column("dns_provider", sa.String(length=128), nullable=True),
        sa.Column("traffic_distribution", sa.String(length=64), nullable=True),
        sa.Column("min_ttl", sa.Integer(), nullable=True),
        sa.Column("has_loop", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_dns_session_domain", "infra_intel_dns_chains", ["session_id", "domain"])

    op.create_table(
        "infra_intel_asn_ip",
        sa.Column("ip_rec_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(length=512), nullable=False),
        sa.Column("ip_address", sa.String(length=128), nullable=False),
        sa.Column("ip_version", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("ip_scope", sa.String(length=64), nullable=False),
        sa.Column("asn", sa.Integer(), nullable=True),
        sa.Column("as_org", sa.String(length=256), nullable=True),
        sa.Column("cidr", sa.String(length=128), nullable=True),
        sa.Column("rdap_org", sa.String(length=256), nullable=True),
        sa.Column("cloud_dataset_provider", sa.String(length=128), nullable=True),
        sa.Column("cloud_dataset_service", sa.String(length=128), nullable=True),
        sa.Column("origin_edge_state", sa.String(length=64), nullable=False),
        sa.Column("is_anycast", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_asn_session_ip", "infra_intel_asn_ip", ["session_id", "ip_address"])

    op.create_table(
        "infra_intel_tls_correlations",
        sa.Column("tls_corr_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(length=512), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False, server_default="443"),
        sa.Column("issuer_org", sa.String(length=256), nullable=True),
        sa.Column("subject_cn", sa.String(length=512), nullable=True),
        sa.Column("san_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cert_sha256", sa.String(length=128), nullable=True),
        sa.Column("tls_version", sa.String(length=64), nullable=True),
        sa.Column("alpn", sa.String(length=64), nullable=True),
        sa.Column("shared_edge_cert", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("matched_provider_id", sa.String(length=128), nullable=True),
        sa.Column("consistent_with_edge", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_tls_session_domain", "infra_intel_tls_correlations", ["session_id", "domain"])

    op.create_table(
        "infra_intel_conflicts",
        sa.Column("conflict_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("classification_id", sa.String(length=64), sa.ForeignKey("infra_intel_classifications.classification_id", ondelete="CASCADE"), nullable=False),
        sa.Column("domain", sa.String(length=512), nullable=False),
        sa.Column("conflict_kind", sa.String(length=64), nullable=False),
        sa.Column("detail_a", sa.Text(), nullable=False),
        sa.Column("detail_b", sa.Text(), nullable=False),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "infra_intel_overrides",
        sa.Column("override_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=True),
        sa.Column("classification_id", sa.String(length=64), nullable=True),
        sa.Column("provider_id", sa.String(length=128), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("corrected_provider", sa.String(length=256), nullable=True),
        sa.Column("corrected_role", sa.String(length=64), nullable=True),
        sa.Column("adjusted_confidence", sa.Float(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("reviewer_note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "infra_intel_snapshots",
        sa.Column("snapshot_id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=64), sa.ForeignKey("infra_intel_sessions.session_id", ondelete="CASCADE"), nullable=False),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("canonical_key", sa.String(length=128), nullable=False),
        sa.Column("ruleset_version", sa.String(length=32), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("total_classifications", sa.Integer(), nullable=False),
        sa.Column("digest_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_infra_snapshots_target", "infra_intel_snapshots", ["target"])

    op.create_table(
        "infra_intel_changes",
        sa.Column("change_id", sa.String(length=64), primary_key=True),
        sa.Column("baseline_snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("current_snapshot_id", sa.String(length=64), nullable=False),
        sa.Column("target", sa.String(length=512), nullable=False),
        sa.Column("subject_identity", sa.String(length=512), nullable=False),
        sa.Column("change_type", sa.String(length=64), nullable=False),
        sa.Column("field_changed", sa.String(length=128), nullable=False),
        sa.Column("before_summary", sa.Text(), nullable=True),
        sa.Column("after_summary", sa.Text(), nullable=True),
        sa.Column("rule_version_changed", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for tbl in (
        "infra_intel_changes",
        "infra_intel_snapshots",
        "infra_intel_overrides",
        "infra_intel_conflicts",
        "infra_intel_tls_correlations",
        "infra_intel_asn_ip",
        "infra_intel_dns_chains",
        "infra_intel_evidence",
        "infra_intel_classifications",
        "infra_provider_rules",
        "infra_provider_catalogue",
        "infra_intel_sessions",
    ):
        op.drop_table(tbl)

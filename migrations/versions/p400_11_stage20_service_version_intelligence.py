"""Stage 20 Service Version Intelligence tables

Revision ID: p400_11
Revises: p400_10
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_11"
down_revision: Union[str, Sequence[str], None] = "p400_10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "service_version_observations" not in existing:
        op.create_table(
            "service_version_observations",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False, server_default='default'),
            sa.Column("asset_id", sa.String(length=128), nullable=False),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("canonical_ip", sa.String(length=64), nullable=False),
            sa.Column("port", sa.Integer(), nullable=False),
            sa.Column("transport", sa.String(length=16), nullable=False, server_default='tcp'),
            sa.Column("protocol", sa.String(length=64), nullable=False, server_default='unknown'),
            sa.Column("service_name", sa.String(length=128), nullable=False, server_default='unknown'),
            sa.Column("product", sa.String(length=128), nullable=True),
            sa.Column("vendor", sa.String(length=128), nullable=True),
            sa.Column("original_version", sa.String(length=64), nullable=True),
            sa.Column("normalized_version_str", sa.String(length=128), nullable=True),
            sa.Column("version_family", sa.String(length=64), nullable=True),
            sa.Column("os_hint", sa.String(length=128), nullable=True),
            sa.Column("os_family", sa.String(length=64), nullable=True),
            sa.Column("banner_raw", sa.String(length=1024), nullable=True),
            sa.Column("headers_raw_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("disclosure_state", sa.String(length=32), nullable=False, server_default='unknown'),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default='unknown'),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default='0.1'),
            sa.Column("confidence_rationale", sa.String(length=512), nullable=True),
            sa.Column("fingerprint_id", sa.String(length=64), nullable=True),
            sa.Column("fingerprint_rule", sa.String(length=255), nullable=True),
            sa.Column("detection_method", sa.String(length=64), nullable=False, server_default='native_banner'),
            sa.Column("tls_observed", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("tls_version", sa.String(length=32), nullable=True),
            sa.Column("cert_fingerprint", sa.String(length=64), nullable=True),
            sa.Column("alpn_selected", sa.String(length=32), nullable=True),
            sa.Column("rtt_ms", sa.Float(), nullable=True),
            sa.Column("tool_id", sa.String(length=64), nullable=False, server_default='reconx_version_engine'),
            sa.Column("tool_version", sa.String(length=32), nullable=True),
            sa.Column("execution_id", sa.String(length=64), nullable=True),
            sa.Column("raw_evidence_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_ver_obs_target", "service_version_observations", ['target'], unique=False)
        op.create_index("ix_ver_obs_canonical_ip", "service_version_observations", ['canonical_ip'], unique=False)
        op.create_index("ix_ver_obs_port", "service_version_observations", ['port'], unique=False)
        op.create_index("ix_ver_obs_product", "service_version_observations", ['product'], unique=False)
        op.create_index("ix_ver_obs_exec_id", "service_version_observations", ['execution_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "service_version_observations" in existing:
        op.drop_table("service_version_observations")

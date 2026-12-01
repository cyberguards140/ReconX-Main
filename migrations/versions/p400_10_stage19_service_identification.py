"""Stage 19 Service Identification tables

Revision ID: p400_10
Revises: p400_09
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_10"
down_revision: Union[str, Sequence[str], None] = "p400_09"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "service_identifications" not in existing:
        op.create_table(
            "service_identifications",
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
            sa.Column("version_hint", sa.String(length=64), nullable=True),
            sa.Column("banner", sa.String(length=512), nullable=True),
            sa.Column("state", sa.String(length=32), nullable=False, server_default='unknown'),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default='unknown'),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default='0.1'),
            sa.Column("detection_method", sa.String(length=64), nullable=False, server_default='native_probe'),
            sa.Column("tls_observed", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("tls_version", sa.String(length=32), nullable=True),
            sa.Column("alpn_selected", sa.String(length=32), nullable=True),
            sa.Column("cert_fingerprint", sa.String(length=64), nullable=True),
            sa.Column("starttls_observed", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("rtt_ms", sa.Float(), nullable=True),
            sa.Column("tool_id", sa.String(length=64), nullable=False, server_default='native_prober'),
            sa.Column("tool_version", sa.String(length=32), nullable=True),
            sa.Column("execution_id", sa.String(length=64), nullable=True),
            sa.Column("raw_evidence_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_srv_id_target", "service_identifications", ['target'], unique=False)
        op.create_index("ix_srv_id_canonical_ip", "service_identifications", ['canonical_ip'], unique=False)
        op.create_index("ix_srv_id_port", "service_identifications", ['port'], unique=False)
        op.create_index("ix_srv_id_protocol", "service_identifications", ['protocol'], unique=False)
        op.create_index("ix_srv_id_tool_id", "service_identifications", ['tool_id'], unique=False)
        op.create_index("ix_srv_id_exec_id", "service_identifications", ['execution_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "service_identifications" in existing:
        op.drop_table("service_identifications")

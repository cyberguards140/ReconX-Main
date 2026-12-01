"""Stage 21 TLS Intelligence tables

Revision ID: p400_12
Revises: p400_11
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_12"
down_revision: Union[str, Sequence[str], None] = "p400_11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "tls_observations" not in existing:
        op.create_table(
            "tls_observations",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False, server_default='default'),
            sa.Column("asset_id", sa.String(length=128), nullable=False),
            sa.Column("target_host", sa.String(length=255), nullable=False),
            sa.Column("target_ip", sa.String(length=64), nullable=False),
            sa.Column("port", sa.Integer(), nullable=False),
            sa.Column("sni_hostname", sa.String(length=255), nullable=True),
            sa.Column("negotiated_protocol", sa.String(length=32), nullable=True),
            sa.Column("negotiated_cipher", sa.String(length=128), nullable=True),
            sa.Column("cipher_suite_iana", sa.String(length=128), nullable=True),
            sa.Column("key_exchange", sa.String(length=32), nullable=True),
            sa.Column("bulk_cipher", sa.String(length=64), nullable=True),
            sa.Column("key_bits", sa.Integer(), nullable=True),
            sa.Column("is_aead", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("has_forward_secrecy", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("alpn_negotiated", sa.String(length=32), nullable=True),
            sa.Column("leaf_cert_fingerprint", sa.String(length=64), nullable=True),
            sa.Column("chain_depth", sa.Integer(), nullable=False, server_default='1'),
            sa.Column("chain_valid", sa.Boolean(), nullable=False, server_default='1'),
            sa.Column("ocsp_stapled", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("ocsp_status", sa.String(length=32), nullable=True),
            sa.Column("session_resumed", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("session_method", sa.String(length=32), nullable=True),
            sa.Column("starttls_protocol", sa.String(length=32), nullable=True),
            sa.Column("is_modern", sa.Boolean(), nullable=False, server_default='0'),
            sa.Column("confidence", sa.String(length=32), nullable=False, server_default='CONFIRMED'),
            sa.Column("confidence_score", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("source_tool", sa.String(length=64), nullable=False, server_default='native_tls_collector'),
            sa.Column("rtt_ms", sa.Float(), nullable=True),
            sa.Column("classifications_json", sa.Text(), nullable=False, server_default='[]'),
            sa.Column("raw_evidence_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_tls_obs_target_host", "tls_observations", ['target_host'], unique=False)
        op.create_index("ix_tls_obs_target_ip", "tls_observations", ['target_ip'], unique=False)
        op.create_index("ix_tls_obs_port", "tls_observations", ['port'], unique=False)
        op.create_index("ix_tls_obs_proto", "tls_observations", ['negotiated_protocol'], unique=False)
        op.create_index("ix_tls_obs_cipher", "tls_observations", ['negotiated_cipher'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "tls_observations" in existing:
        op.drop_table("tls_observations")

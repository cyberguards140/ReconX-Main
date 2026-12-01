"""Stage 18 Port Discovery tables

Revision ID: p400_09
Revises: p400_08
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "p400_09"
down_revision: Union[str, Sequence[str], None] = "p400_08"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    existing = set(inspector.get_table_names())
    if "port_discoveries" not in existing:
        op.create_table(
            "port_discoveries",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=False, server_default='default'),
            sa.Column("target", sa.String(length=255), nullable=False),
            sa.Column("canonical_ip", sa.String(length=64), nullable=False),
            sa.Column("port", sa.Integer(), nullable=False),
            sa.Column("protocol", sa.String(length=16), nullable=False, server_default='tcp'),
            sa.Column("state", sa.String(length=32), nullable=False, server_default='open'),
            sa.Column("original_state", sa.String(length=64), nullable=True),
            sa.Column("reason", sa.String(length=128), nullable=True),
            sa.Column("service_hint", sa.String(length=128), nullable=True),
            sa.Column("banner", sa.String(length=512), nullable=True),
            sa.Column("tool_id", sa.String(length=64), nullable=False, server_default='nmap'),
            sa.Column("scan_technique", sa.String(length=32), nullable=False, server_default='tcp_connect'),
            sa.Column("confidence", sa.Float(), nullable=False, server_default='1.0'),
            sa.Column("execution_id", sa.String(length=64), nullable=True),
            sa.Column("raw_data_json", sa.Text(), nullable=False, server_default='{}'),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default='CURRENT_TIMESTAMP'),
            sa.PrimaryKeyConstraint('id'),
        )
        op.create_index("ix_port_disc_target", "port_discoveries", ['target'], unique=False)
        op.create_index("ix_port_disc_canonical_ip", "port_discoveries", ['canonical_ip'], unique=False)
        op.create_index("ix_port_disc_port", "port_discoveries", ['port'], unique=False)
        op.create_index("ix_port_disc_tool_id", "port_discoveries", ['tool_id'], unique=False)
        op.create_index("ix_port_disc_exec_id", "port_discoveries", ['execution_id'], unique=False)

def downgrade() -> None:
    conn = op.get_bind()
    existing = set(sa.inspect(conn).get_table_names())
    if "port_discoveries" in existing:
        op.drop_table("port_discoveries")

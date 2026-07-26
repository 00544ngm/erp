"""add purchase_order_id to sales_order

Revision ID: f1a2b3c4d5e6
Revises: e0b5c0f7a3d2
Create Date: 2026-07-26 10:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'f1a2b3c4d5e6'
down_revision: Union[str, None] = 'd3f8a1b2c4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    from sqlalchemy import inspect
    conn = op.get_bind()
    inspector = inspect(conn)
    cols = [c['name'] for c in inspector.get_columns(table)]
    return column in cols


def upgrade() -> None:
    if not _column_exists('sales_order', 'purchase_order_id'):
        op.add_column('sales_order',
            sa.Column('purchase_order_id', sa.Integer(), sa.ForeignKey('purchase_order.id'), index=True, nullable=True, comment='关联采购单ID')
        )


def downgrade() -> None:
    if _column_exists('sales_order', 'purchase_order_id'):
        op.drop_column('sales_order', 'purchase_order_id')

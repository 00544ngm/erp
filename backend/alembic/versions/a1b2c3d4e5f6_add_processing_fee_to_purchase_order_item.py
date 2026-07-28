"""add processing_fee to purchase_order_item

Revision ID: a1b2c3d4e5f6
Revises: 9b8c7d6e5f4a
Create Date: 2026-07-28 12:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '9b8c7d6e5f4a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _column_exists(table: str, column: str) -> bool:
    from sqlalchemy import inspect
    conn = op.get_bind()
    inspector = inspect(conn)
    cols = [c['name'] for c in inspector.get_columns(table)]
    return column in cols


def upgrade() -> None:
    if not _column_exists('purchase_order_item', 'processing_fee'):
        op.add_column('purchase_order_item',
            sa.Column('processing_fee', sa.Numeric(12, 2), server_default='0', nullable=True, comment='加工费(含税)')
        )


def downgrade() -> None:
    if _column_exists('purchase_order_item', 'processing_fee'):
        op.drop_column('purchase_order_item', 'processing_fee')

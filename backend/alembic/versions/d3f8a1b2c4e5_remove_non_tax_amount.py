"""remove non_tax_amount from purchase_order_item and sales_order_item

Revision ID: d3f8a1b2c4e5
Revises: e0b5c0f7a3d2
Create Date: 2026-07-25 23:50:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'd3f8a1b2c4e5'
down_revision: Union[str, None] = 'e0b5c0f7a3d2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column('purchase_order_item', 'non_tax_amount')
    op.drop_column('sales_order_item', 'non_tax_amount')


def downgrade() -> None:
    op.add_column('purchase_order_item', sa.Column('non_tax_amount', sa.Numeric(12, 2), comment='不含税额'))
    op.add_column('sales_order_item', sa.Column('non_tax_amount', sa.Numeric(12, 2), comment='不含税额'))

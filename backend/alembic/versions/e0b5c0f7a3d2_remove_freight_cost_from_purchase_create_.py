"""remove freight_cost/other_cost from purchase_order, create freight_settlement

Revision ID: e0b5c0f7a3d2
Revises: 65747e70d828
Create Date: 2026-07-25 23:30:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'e0b5c0f7a3d2'
down_revision: Union[str, None] = '65747e70d828'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    from sqlalchemy import inspect
    conn = op.get_bind()
    inspector = inspect(conn)
    return name in inspector.get_table_names()


def _column_exists(table: str, column: str) -> bool:
    from sqlalchemy import inspect
    conn = op.get_bind()
    inspector = inspect(conn)
    cols = [c['name'] for c in inspector.get_columns(table)]
    return column in cols


def upgrade() -> None:
    # 删除 purchase_order 的运费/其他费用字段（部分环境可能没有这些列）
    if _column_exists('purchase_order', 'other_cost'):
        op.drop_column('purchase_order', 'other_cost')
    if _column_exists('purchase_order', 'freight_cost'):
        op.drop_column('purchase_order', 'freight_cost')
    # 创建 freight_settlement 表（部分环境可能已存在）
    if _table_exists('freight_settlement'):
        return
    op.create_table('freight_settlement',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('sales_order_id', sa.Integer(), nullable=False),
        sa.Column('freight_cost', sa.Numeric(12, 2), nullable=True, comment='运费（税前）'),
        sa.Column('freight_tax', sa.Numeric(12, 2), nullable=True, comment='运费税额'),
        sa.Column('freight_total', sa.Numeric(12, 2), nullable=True, comment='运费（含税）'),
        sa.Column('other_cost', sa.Numeric(12, 2), nullable=True, comment='其他费用（税前）'),
        sa.Column('other_tax', sa.Numeric(12, 2), nullable=True, comment='其他费用税额'),
        sa.Column('other_total', sa.Numeric(12, 2), nullable=True, comment='其他费用（含税）'),
        sa.Column('remark', sa.Text(), nullable=True, comment='备注'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['sales_order_id'], ['sales_order.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_freight_settlement_sales_order_id'), 'freight_settlement', ['sales_order_id'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_freight_settlement_sales_order_id'), table_name='freight_settlement')
    op.drop_table('freight_settlement')
    op.add_column('purchase_order', sa.Column('freight_cost', sa.Numeric(12, 2), server_default='0', comment='运费'))
    op.add_column('purchase_order', sa.Column('other_cost', sa.Numeric(12, 2), server_default='0', comment='其他费用'))

"""add min_stock to item

Revision ID: 9b8c7d6e5f4a
Revises: 8a7a5e88b399
Create Date: 2026-07-28 12:52:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '9b8c7d6e5f4a'
down_revision: Union[str, None] = '8a7a5e88b399'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('item', sa.Column('min_stock', sa.Float(), server_default='0', nullable=False, comment='最低库存预警值'))


def downgrade() -> None:
    op.drop_column('item', 'min_stock')

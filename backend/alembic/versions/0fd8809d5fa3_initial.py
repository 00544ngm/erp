"""initial

Revision ID: 0fd8809d5fa3
Revises: 
Create Date: 2026-07-24 10:02:45.786379
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '0fd8809d5fa3'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

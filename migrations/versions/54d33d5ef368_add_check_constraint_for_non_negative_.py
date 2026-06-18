"""Add check constraint for non-negative inventory quantity

Revision ID: 54d33d5ef368
Revises: d55ff1006735
Create Date: 2026-03-06 02:42:48.136036

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision: str = '54d33d5ef368'
down_revision: Union[str, Sequence[str], None] = 'd55ff1006735'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('inventory_items', schema=None) as batch_op:
        batch_op.create_check_constraint(
            'chk_inventory_quantity_non_negative',
            'quantity >= 0'
        )

def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('inventory_items', schema=None) as batch_op:
        batch_op.drop_constraint('chk_inventory_quantity_non_negative', type_='check')


"""Remove age verification column

Revision ID: remove_age_verification
Revises: initial_migration
Create Date: 2025-09-16

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'remove_age_verification'
down_revision = 'initial_migration'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Remove age_verified column from users table."""
    op.drop_column('users', 'age_verified')


def downgrade() -> None:
    """Add back age_verified column to users table."""
    op.add_column('users', sa.Column('age_verified', sa.Boolean(), default=False))

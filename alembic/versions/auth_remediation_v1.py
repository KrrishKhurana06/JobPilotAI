"""Authentication remediation migration.

Adds:
- hashed_password column to user_profiles
- is_active column to user_profiles
- read column to follow_ups
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite

# revision identifiers, used by Alembic.
revision = "auth_remediation_v1"
down_revision = "merge_mission_07_with_mission_11"
branch_labels = None
depends_on = None


def upgrade():
    # Add hashed_password column to user_profiles
    # Using nullable=True for backward compatibility with existing data
    op.add_column('user_profiles', sa.Column('hashed_password', sa.String(255), nullable=True))
    
    # Add is_active column to user_profiles
    op.add_column('user_profiles', sa.Column('is_active', sa.Boolean(), nullable=False, server_default='1'))
    
    # Add read column to follow_ups
    op.add_column('follow_ups', sa.Column('read', sa.Boolean(), nullable=False, server_default='0'))
    
    # Create indices for authentication queries
    op.create_index('ix_user_profiles_email', 'user_profiles', ['email'])


def downgrade():
    # Remove columns in reverse order
    op.drop_column('follow_ups', 'read')
    op.drop_column('user_profiles', 'is_active')
    op.drop_column('user_profiles', 'hashed_password')
    
    # Drop index
    op.drop_index('ix_user_profiles_email', table_name='user_profiles')
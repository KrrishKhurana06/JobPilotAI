"""Add job discovery extensions

Revision ID: add_job_discovery_extensions
Revises: cb0dfb34d65e
Create Date: 2026-12-18 20:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_job_discovery_extensions'
down_revision: Union[str, Sequence[str], None] = 'cb0dfb34d65e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - add columns to existing job_listings table"""

    # Add columns to job_listings for comprehensive job discovery data
    with op.batch_alter_table('job_listings') as batch_op:
        batch_op.add_column('country', sa.String(length=3))
        batch_op.add_column('employment_type', sa.String(length=50))
        batch_op.add_column('experience_level', sa.String(length=50))
        batch_op.add_column('salary_min', sa.Integer())
        batch_op.add_column('salary_max', sa.Integer())
        batch_op.add_column('salary_currency', sa.String(length=10))
        batch_op.add_column('work_arrangement', sa.String(length=20))
        batch_op.add_column('discovered_date', sa.DateTime(timezone=True))
        batch_op.add_column('skills_required', sa.JSON())
        batch_op.add_column('skills_preferred', sa.JSON())
        batch_op.add_column('source_name', sa.String(length=100))
        batch_op.add_column('source_metadata', sa.JSON())
        batch_op.add_column('content_hash', sa.String(length=32))

    # Create new tables for job discovery
    op.create_table(
        'job_source_configs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('job_source_id', sa.String(length=36), nullable=False),
        sa.Column('api_key_hash', sa.String(length=255), nullable=True),
        sa.Column('api_secret_hash', sa.String(length=255), nullable=True),
        sa.Column('app_id', sa.String(length=100), nullable=True),
        sa.Column('rate_limit', sa.Integer(), nullable=True),
        sa.Column('last_request_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('schedule', sa.String(length=100), nullable=True),
        sa.Column('last_scraped_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_healthy', sa.Boolean(), nullable=True),
        sa.Column('health_check_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['job_source_id'], ['job_sources.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('job_source_id')
    )

    op.create_table(
        'job_content_hashes',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('content_hash', sa.String(length=32), nullable=False),
        sa.Column('job_listing_id', sa.String(length=36), nullable=False),
        sa.Column('source_name', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['job_listing_id'], ['job_listings.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('content_hash')
    )
    op.create_index('ix_job_content_hashes_hash', 'job_content_hashes', ['content_hash'])
    op.create_index('ix_job_content_hashes_created', 'job_content_hashes', ['created_at'])

    op.create_table(
        'connector_configs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('source_name', sa.String(length=100), nullable=False),
        sa.Column('config', sa.JSON(), nullable=False),
        sa.Column('is_enabled', sa.Boolean(), nullable=True),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('source_name')
    )

    # Add indexes for new columns
    if op.get_bind().dialect.name != 'sqlite':
        op.create_index(op.f('ix_job_listings_country'), 'job_listings', ['country'])
        op.create_index(op.f('ix_job_listings_discovered_date'), 'job_listings', ['discovered_date'])
        op.create_index(op.f('ix_job_listings_content_hash'), 'job_listings', ['content_hash'])


def downgrade() -> None:
    """Downgrade schema - remove added columns and tables"""

    op.drop_table('connector_configs')
    op.drop_table('job_content_hashes')
    op.drop_table('job_source_configs')

    with op.batch_alter_table('job_listings') as batch_op:
        batch_op.drop_column('content_hash')
        batch_op.drop_column('source_metadata')
        batch_op.drop_column('source_name')
        batch_op.drop_column('skills_required')
        batch_op.drop_column('skills_preferred')
        batch_op.drop_column('discovered_date')
        batch_op.drop_column('work_arrangement')
        batch_op.drop_column('salary_currency')
        batch_op.drop_column('salary_max')
        batch_op.drop_column('salary_min')
        batch_op.drop_column('experience_level')
        batch_op.drop_column('employment_type')
        batch_op.drop_column('country')


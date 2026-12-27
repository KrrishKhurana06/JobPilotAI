"""Add career profile data models for Mission 07.

Revision ID: a8b9c1d2e3f4
Revises: a7f4c2e6b8d1f5a9
"""

from typing import Union, Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import sqlite


# revision identifiers, used by Alembic.
revision: str = 'a8b9c1d2e3f4'
down_revision: Union[str, Sequence[str], None] = 'a7f4c2e6b8d1f5a9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add career profile tables."""
    # Education table
    op.create_table(
        'education',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_profile_id', sa.String(length=36), nullable=False),
        sa.Column('degree', sa.String(length=255), nullable=False),
        sa.Column('institution', sa.String(255), nullable=False),
        sa.Column('field_of_study', sa.String(255), nullable=True),
        sa.Column('graduation_year', sa.Integer(), nullable=True),
        sa.Column('start_year', sa.Integer(), nullable=True),
        sa.Column('end_year', sa.Integer(), nullable=True),
        sa.Column('current', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, onupdate=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_profile_id'], ['user_profiles.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_education_user_profile_id', 'education', ['user_profile_id'])
    op.create_index('ix_education_graduation_year', 'education', ['graduation_year'])

    # Certifications table
    op.create_table(
        'certifications',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_profile_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('issuing_organization', sa.String(255), nullable=False),
        sa.Column('issue_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expiry_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('credential_id', sa.String(255), nullable=True),
        sa.Column('credential_url', sa.String(500), nullable=True),
        sa.Column('verified', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, onupdate=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_profile_id'], ['user_profiles.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_certifications_user_profile_id', 'certifications', ['user_profile_id'])
    op.create_index('ix_certifications_verified', 'certifications', ['verified'])

    # WorkExperiences table
    op.create_table(
        'work_experiences',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_profile_id', sa.String(length=36), nullable=False),
        sa.Column('job_title', sa.String(255), nullable=False),
        sa.Column('company', sa.String(255), nullable=False),
        sa.Column('location', sa.String(255), nullable=True),
        sa.Column('start_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('current', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('achievements', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, onupdate=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_profile_id'], ['user_profiles.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_work_experiences_user_profile_id', 'work_experiences', ['user_profile_id'])

    # Skills table
    op.create_table(
        'skills',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_profile_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('proficiency', sa.String(50), nullable=False, server_default='beginner'),
        sa.Column('years_experience', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('last_updated', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_profile_id'], ['user_profiles.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_skills_user_profile_id', 'skills', ['user_profile_id'])


def downgrade() -> None:
    """Remove career profile tables."""
    op.drop_table('skills')
    op.drop_index('ix_work_experiences_user_profile_id', 'work_experiences')
    op.drop_table('work_experiences')
    op.drop_index('ix_certifications_verified', 'certifications')
    op.drop_index('ix_certifications_user_profile_id', 'certifications')
    op.drop_table('certifications')
    op.drop_index('ix_education_user_profile_id', 'education')
    op.drop_table('education')
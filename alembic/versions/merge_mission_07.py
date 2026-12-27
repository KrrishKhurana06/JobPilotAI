"""Merge career profile and job discovery migrations"""

from typing import Union, Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'merge_mission_07_with_mission_11'
down_revision: Union[str, Sequence[str], None] = ('a8b9c1d2e3f4', 'add_job_discovery_extensions')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Merge operation - no-op."""
    pass


def downgrade() -> None:
    """Merge operation - no-op."""
    pass
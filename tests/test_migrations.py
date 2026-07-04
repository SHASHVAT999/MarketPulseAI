"""Tests for Alembic migrations.

Verifies that the migration scripts can be applied and rolled back successfully.
"""

import os

import pytest
from alembic.config import Config

from alembic import command


@pytest.fixture
def alembic_config():
    """Create an Alembic configuration object."""
    # Build the path to the root alembic.ini
    root_dir = os.path.dirname(os.path.dirname(__file__))
    alembic_ini_path = os.path.join(root_dir, "alembic.ini")

    config = Config(alembic_ini_path)
    config.set_main_option("script_location", os.path.join(root_dir, "alembic"))

    # We want to test with a clean in-memory SQLite database
    # to avoid modifying the real test database.
    # We use a file-based temporary SQLite DB because in-memory SQLite
    # sometimes drops tables between connections if not handled carefully.
    db_path = os.path.join(root_dir, "test_migrations.db")
    config.set_main_option("sqlalchemy.url", f"sqlite+aiosqlite:///{db_path}")

    yield config

    # Cleanup
    if os.path.exists(db_path):
        os.remove(db_path)


def test_migrations_up_down_up(alembic_config):
    """Test that migrations can apply, rollback, and apply again.

    This is a standard pattern to verify that migrations are
    properly defined in both directions (upgrade and downgrade).
    """
    # 1. Upgrade to head
    command.upgrade(alembic_config, "head")

    # 2. Downgrade to base
    command.downgrade(alembic_config, "base")

    # 3. Upgrade to head again
    command.upgrade(alembic_config, "head")

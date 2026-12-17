"""Alembic configuration for database migrations"""

from logging.config import dictConfig

from alembic import command
from alembic.config import Config

# Configure alembic logging
dictConfig({
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(levelname)s %(message)s",
        }
    },
    "handlers": {
        "console": {
            "formatter": "default",
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
        }
    },
    "loggers": {
        "alembic": {
            "level": "INFO",
            "handlers": ["console"],
            "propagate": False,
        }
    },
})


def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", "sqlite:///./storage/jobpilot.db")
    command.stamp_head(config)


def run_migrations_online():
    """Run migrations in 'online' mode."""
    config = Config("alembic.ini")
    command.stamp_head(config)


if __name__ == "__main__":
    run_migrations_online()

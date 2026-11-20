from unittest.mock import MagicMock

import pytest
from django.core.management import get_commands
from django.core.management.commands.migrate import Command as DjangoMigrateCommand

from users.management.commands.migrate import Command, MIGRATION_LOCK_ID, migration_lock


def postgres_connection():
    connection = MagicMock(vendor="postgresql")
    return connection, connection.copy.return_value


def test_migrate_override_is_discovered():
    assert get_commands()["migrate"] == "users"
    assert issubclass(Command, DjangoMigrateCommand)


def test_postgres_lock_is_held_on_separate_connection_and_released():
    connection, lock = postgres_connection()
    cursor = lock.cursor.return_value.__enter__.return_value
    with migration_lock(connection):
        lock.set_autocommit.assert_called_once_with(False)
        cursor.execute.assert_any_call("SELECT pg_advisory_xact_lock(%s)", [MIGRATION_LOCK_ID])
        lock.rollback.assert_not_called()
        lock.close.assert_not_called()
    connection.copy.assert_called_once_with(alias="migration_lock")
    lock.rollback.assert_called_once()
    lock.close.assert_called_once()
    connection.cursor.assert_not_called()


def test_lock_is_released_when_migration_raises():
    connection, lock = postgres_connection()
    with pytest.raises(RuntimeError, match="failed migration"):
        with migration_lock(connection):
            raise RuntimeError("failed migration")
    lock.rollback.assert_called_once()
    lock.close.assert_called_once()


def test_failed_lock_acquisition_closes_connection():
    connection, lock = postgres_connection()
    lock.cursor.return_value.__enter__.return_value.execute.side_effect = RuntimeError("lock unavailable")
    with pytest.raises(RuntimeError, match="lock unavailable"):
        with migration_lock(connection):
            pytest.fail("migration must not run without its lock")
    lock.close.assert_called_once()


def test_non_postgres_migrations_do_not_acquire_postgres_lock():
    connection = MagicMock(vendor="sqlite")
    with migration_lock(connection):
        pass
    connection.copy.assert_not_called()

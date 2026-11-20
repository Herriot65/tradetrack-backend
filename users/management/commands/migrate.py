"""Serialize migrations across Render services sharing a PostgreSQL database."""
from contextlib import contextmanager

from django.core.management.commands.migrate import Command as MigrateCommand
from django.db import connections

# Stable application-wide lock in this database, shared by all deploy runners.
MIGRATION_LOCK_ID = 736249081224103


@contextmanager
def migration_lock(connection):
    if connection.vendor != "postgresql":
        yield
        return
    # Keep a separate transaction open for the lock. Transaction-level locks
    # work with transaction poolers; the normal migration connection stays free
    # to commit each migration or run non-atomic migrations when required.
    lock_connection = connection.copy(alias="migration_lock")
    try:
        lock_connection.ensure_connection()
        lock_connection.set_autocommit(False)
        with lock_connection.cursor() as cursor:
            cursor.execute("SET LOCAL lock_timeout = '10min'")
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [MIGRATION_LOCK_ID])
        yield
    finally:
        try:
            if lock_connection.connection is not None:
                lock_connection.rollback()
        finally:
            lock_connection.close()


class Command(MigrateCommand):
    def handle(self, *args, **options):
        with migration_lock(connections[options["database"]]):
            return super().handle(*args, **options)

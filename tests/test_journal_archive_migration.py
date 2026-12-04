"""Migration rehearsal uses only the disposable pytest database."""
from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from core.models import Journal, Trade
from tests.factories import JournalFactory, TradeFactory


@pytest.mark.django_db(transaction=True)
def test_existing_journal_history_survives_archive_field_migration():
    journal = JournalFactory(starting_capital=Decimal("6789.12"), currency="EUR")
    trade = TradeFactory(journal=journal)
    before_journal = Journal.objects.values().get(pk=journal.pk)
    before_trade = Trade.objects.values().get(pk=trade.pk)
    latest = [("core", "0018_journal_is_archived")]
    try:
        MigrationExecutor(connection).migrate([("core", "0017_cloud_drafts_and_upload_ids")])
        MigrationExecutor(connection).migrate(latest)
        assert Journal.objects.values().get(pk=journal.pk) == before_journal
        assert Trade.objects.values().get(pk=trade.pk) == before_trade
        assert Journal.objects.get(pk=journal.pk).is_archived is False
    finally:
        MigrationExecutor(connection).migrate(latest)

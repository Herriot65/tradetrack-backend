from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone
from users.models import AuthSession


class Command(BaseCommand):
    help = "Remove expired browser sessions (run daily alongside flushexpiredtokens)."

    def handle(self, *args, **options):
        now = timezone.now()
        count, _ = AuthSession.objects.filter(Q(expires_at__lte=now) | Q(absolute_expires_at__lte=now)).delete()
        self.stdout.write(f"Deleted {count} expired sessions.")

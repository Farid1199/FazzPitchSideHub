"""
Management command: expire_opportunities

Automatically closes stale Opportunity records by setting is_open=False
and auto_expired=True under these conditions:

  1. No application_deadline set AND published_date is older than 21 days
     AND is_open is True.
  2. application_deadline is set, is in the past AND is_open is True.

Safe to run repeatedly (idempotent): only touches records that still have
is_open=True, so re-running has no extra effect.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from users.models import Opportunity


class Command(BaseCommand):
    help = "Automatically expire stale or past-deadline opportunities."

    def handle(self, *args, **options):
        now = timezone.now()
        today = now.date()
        cutoff = now - timedelta(days=21)

        # --- Case 1: No deadline, published > 21 days ago ---
        no_deadline_qs = Opportunity.objects.filter(
            is_open=True,
            application_deadline__isnull=True,
            published_date__lt=cutoff,
        )
        no_deadline_count = no_deadline_qs.update(is_open=False, auto_expired=True)

        # --- Case 2: Deadline set and in the past ---
        past_deadline_qs = Opportunity.objects.filter(
            is_open=True,
            application_deadline__isnull=False,
            application_deadline__lt=today,
        )
        past_deadline_count = past_deadline_qs.update(is_open=False, auto_expired=True)

        total = no_deadline_count + past_deadline_count

        self.stdout.write(
            self.style.SUCCESS(
                f"expire_opportunities complete: {total} opportunity/ies expired "
                f"({no_deadline_count} past 21-day cutoff, "
                f"{past_deadline_count} past application deadline)."
            )
        )

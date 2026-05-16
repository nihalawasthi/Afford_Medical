from django.core.management.base import BaseCommand

from core.deliverables import run_priority_inbox


class Command(BaseCommand):
    help = "Run priority inbox deliverable and write artifacts."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=10)

    def handle(self, *args, **options):
        payload = run_priority_inbox(limit=max(1, int(options["limit"])))
        self.stdout.write(self.style.SUCCESS(f"Priority inbox complete for top {payload['topCount']} notifications."))

from django.core.management.base import BaseCommand

from core.deliverables import run_vehicle_scheduling


class Command(BaseCommand):
    help = "Run vehicle scheduling deliverable and write artifacts."

    def handle(self, *args, **options):
        payload = run_vehicle_scheduling()
        self.stdout.write(self.style.SUCCESS(f"Vehicle scheduling complete for {payload['depotCount']} depots."))

from __future__ import annotations

import django
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "afford_backend.settings")
django.setup()

from core.deliverables import run_vehicle_scheduling  # noqa: E402


if __name__ == "__main__":
    run_vehicle_scheduling()

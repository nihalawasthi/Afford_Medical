from __future__ import annotations

from django.http import JsonResponse
from django.views.decorators.http import require_GET

from core.custom_logger import CustomLogger
from core.deliverables import run_priority_inbox, run_vehicle_scheduling


logger = CustomLogger("CoreViews")


@require_GET
def health(request):
	logger.info("health_called", {"path": request.path})
	return JsonResponse({"status": "ok"})


@require_GET
def vehicle_scheduling_run(request):
	try:
		payload = run_vehicle_scheduling()
		return JsonResponse(payload, status=200)
	except Exception as exc:  # pylint: disable=broad-except
		logger.error("vehicle_scheduling_failed", {"error": str(exc)})
		return JsonResponse({"error": str(exc)}, status=500)


@require_GET
def priority_notifications(request):
	try:
		raw_limit = request.GET.get("limit", "10")
		limit = max(1, int(raw_limit))
		payload = run_priority_inbox(limit=limit)
		return JsonResponse(payload, status=200)
	except Exception as exc:  # pylint: disable=broad-except
		logger.error("priority_notifications_failed", {"error": str(exc)})
		return JsonResponse({"error": str(exc)}, status=500)

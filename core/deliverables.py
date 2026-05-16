from __future__ import annotations

from typing import Any

from core.api_client import AffordAPIClient
from core.artifact_utils import ArtifactWriter
from core.custom_logger import CustomLogger
from core.priority_inbox import PriorityInboxService
from core.vehicle_scheduler import Task, VehicleScheduler


logger = CustomLogger("Deliverables")


def run_vehicle_scheduling() -> dict[str, Any]:
    client = AffordAPIClient()
    scheduler = VehicleScheduler()
    writer = ArtifactWriter("vehicle_scheduling")

    depots_payload = client.get_json("depots")
    vehicles_payload = client.get_json("vehicles")

    tasks = [
        Task(
            task_id=item["TaskID"],
            duration=int(item["Duration"]),
            impact=int(item["Impact"]),
        )
        for item in vehicles_payload.get("vehicles", [])
    ]

    depot_results: list[dict[str, Any]] = []
    for depot in depots_payload.get("depots", []):
        depot_id = int(depot["ID"])
        mechanic_hours = int(depot["MechanicHours"])
        optimized = scheduler.maximize_impact(tasks=tasks, mechanic_hours=mechanic_hours)
        optimized["depotID"] = depot_id
        depot_results.append(optimized)

    payload: dict[str, Any] = {
        "depotCount": len(depot_results),
        "taskCount": len(tasks),
        "results": depot_results,
    }

    writer.write_json("vehicle_schedule_results.json", payload)

    screenshot_lines: list[str] = [
        "Vehicle Scheduling Output",
        "",
        f"Total Depots: {payload['depotCount']}",
        f"Total Tasks: {payload['taskCount']}",
        "",
    ]
    for result in depot_results:
        screenshot_lines.append(
            f"Depot {result['depotID']}: Hours={result['mechanicHours']} Impact={result['totalImpact']} Duration={result['totalDuration']}"
        )

    writer.write_text_screenshot(
        "vehicle_schedule_output.png",
        "Afford Vehicle Scheduling - Computed Output",
        screenshot_lines,
    )

    logger.info("vehicle_scheduling_completed", {"depot_count": len(depot_results)})
    return payload


def run_priority_inbox(limit: int = 10) -> dict[str, Any]:
    client = AffordAPIClient()
    inbox_service = PriorityInboxService()
    writer = ArtifactWriter("priority_inbox")

    notifications_payload = client.get_json("notifications")
    notifications = inbox_service.to_notifications(notifications_payload.get("notifications", []))
    top = inbox_service.top_n(notifications, n=limit)

    payload: dict[str, Any] = {
        "inputCount": len(notifications),
        "topCount": len(top),
        "topNotifications": top,
    }

    writer.write_json("top_notifications.json", payload)

    screenshot_lines = [
        "Priority Inbox Output",
        "",
        f"Input Notifications: {payload['inputCount']}",
        f"Top Selected: {payload['topCount']}",
        "",
    ]
    for item in top:
        screenshot_lines.append(
            f"{item['Type']} | {item['Message']} | score={item['PriorityScore']} | {item['Timestamp']}"
        )

    writer.write_text_screenshot(
        "top_notifications_output.png",
        "Afford Priority Inbox - Top Notifications",
        screenshot_lines,
    )

    logger.info("priority_inbox_completed", {"top_count": len(top)})
    return payload

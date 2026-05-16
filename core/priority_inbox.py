from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import heapq
from typing import Any

from core.custom_logger import CustomLogger


TYPE_WEIGHT = {
    "Placement": 3.0,
    "Result": 2.0,
    "Event": 1.0,
}


@dataclass(frozen=True)
class Notification:
    notification_id: str
    notification_type: str
    message: str
    timestamp: datetime


class PriorityInboxService:
    def __init__(self) -> None:
        self.logger = CustomLogger("PriorityInboxService")

    @staticmethod
    def _parse_timestamp(raw_ts: str) -> datetime:
        parsed = datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S")
        return parsed.replace(tzinfo=timezone.utc)

    def to_notifications(self, raw_items: list[dict[str, Any]]) -> list[Notification]:
        notifications: list[Notification] = []
        for item in raw_items:
            notifications.append(
                Notification(
                    notification_id=item["ID"],
                    notification_type=item["Type"],
                    message=item["Message"],
                    timestamp=self._parse_timestamp(item["Timestamp"]),
                )
            )
        return notifications

    def _score(self, item: Notification, newest_time: datetime) -> float:
        weight_score = TYPE_WEIGHT.get(item.notification_type, 0.0) * 100000.0
        recency_seconds = (newest_time - item.timestamp).total_seconds()
        recency_score = max(0.0, 100000.0 - recency_seconds)
        return weight_score + recency_score

    def top_n(self, notifications: list[Notification], n: int = 10) -> list[dict[str, Any]]:
        if not notifications or n <= 0:
            return []

        newest = max(item.timestamp for item in notifications)
        heap: list[tuple[float, Notification]] = []

        for item in notifications:
            scored = self._score(item, newest)
            if len(heap) < n:
                heapq.heappush(heap, (scored, item))
            elif scored > heap[0][0]:
                heapq.heapreplace(heap, (scored, item))

        result = sorted(heap, key=lambda x: x[0], reverse=True)
        top_items = [
            {
                "ID": item.notification_id,
                "Type": item.notification_type,
                "Message": item.message,
                "Timestamp": item.timestamp.isoformat(),
                "PriorityScore": round(score, 3),
            }
            for score, item in result
        ]

        self.logger.info(
            "priority_top_n_computed",
            {
                "input_count": len(notifications),
                "top_n": n,
                "output_count": len(top_items),
            },
        )
        return top_items

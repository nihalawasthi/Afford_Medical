from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from core.custom_logger import CustomLogger


@dataclass(frozen=True)
class Task:
    task_id: str
    duration: int
    impact: int


class VehicleScheduler:
    def __init__(self) -> None:
        self.logger = CustomLogger("VehicleScheduler")

    def maximize_impact(self, tasks: list[Task], mechanic_hours: int) -> dict[str, Any]:
        n = len(tasks)
        cap = mechanic_hours

        dp = [[0] * (cap + 1) for _ in range(n + 1)]

        for i in range(1, n + 1):
            task = tasks[i - 1]
            for hours in range(cap + 1):
                skip = dp[i - 1][hours]
                take = 0
                if task.duration <= hours:
                    take = task.impact + dp[i - 1][hours - task.duration]
                dp[i][hours] = max(skip, take)

        selected: list[Task] = []
        remaining_hours = cap
        for i in range(n, 0, -1):
            if dp[i][remaining_hours] != dp[i - 1][remaining_hours]:
                task = tasks[i - 1]
                selected.append(task)
                remaining_hours -= task.duration

        selected.reverse()
        total_hours = sum(t.duration for t in selected)
        total_impact = sum(t.impact for t in selected)

        self.logger.info(
            "schedule_computed",
            {
                "task_count": n,
                "mechanic_hours": mechanic_hours,
                "selected_count": len(selected),
                "selected_total_hours": total_hours,
                "selected_total_impact": total_impact,
            },
        )

        return {
            "mechanicHours": mechanic_hours,
            "selectedTasks": [
                {"TaskID": t.task_id, "Duration": t.duration, "Impact": t.impact}
                for t in selected
            ],
            "totalDuration": total_hours,
            "totalImpact": total_impact,
        }

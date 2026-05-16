from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import requests

from django.conf import settings
from core.evaluation_auth import EvaluationAuthProvider


class CustomLogger:
    """Lightweight file logger used across the project.

    This intentionally avoids language-native logging frameworks to align
    with the test requirement of using a custom logging middleware.
    """

    _lock = threading.Lock()
    _package_map = {
        "AffordAPIClient": "service",
        "RequestResponseLoggingMiddleware": "middleware",
        "VehicleScheduler": "service",
        "PriorityInboxService": "service",
        "ArtifactWriter": "utils",
        "Deliverables": "service",
        "CoreViews": "controller",
    }
    _level_map = {
        "INFO": "info",
        "WARNING": "warn",
        "ERROR": "error",
    }

    def __init__(self, component: str) -> None:
        self.component = component
        self.log_file = Path(settings.LOGS_DIR) / "app.log"
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.auth_provider = EvaluationAuthProvider()
        self.remote_timeout_seconds = 5

    def _write(self, level: str, message: str, extra: dict[str, Any] | None = None) -> None:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "component": self.component,
            "message": message,
        }
        if extra:
            payload["extra"] = extra

        line = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        with self._lock:
            with self.log_file.open("a", encoding="utf-8") as log_handle:
                log_handle.write(line + "\n")

        if settings.AFFORD_REMOTE_LOGGING_ENABLED:
            self._send_remote_log(level=level, message=message, extra=extra)

    def _send_remote_log(self, level: str, message: str, extra: dict[str, Any] | None = None) -> None:
        remote_level = self._level_map.get(level.upper(), "info")
        package = self._package_map.get(self.component, "utils")
        stack = settings.AFFORD_LOG_STACK.strip().lower() or "backend"

        message_parts = [f"{self.component}: {message}"]
        if extra:
            message_parts.append(json.dumps(extra, separators=(",", ":"), ensure_ascii=True))
        remote_message = " | ".join(message_parts)

        try:
            headers = self.auth_provider.authorization_header()
        except Exception:
            return

        try:
            requests.post(
                f"{settings.AFFORD_API_BASE_URL.rstrip('/')}/logs",
                headers=headers,
                json={
                    "stack": stack,
                    "level": remote_level,
                    "package": package,
                    "message": remote_message,
                },
                timeout=self.remote_timeout_seconds,
            )
        except requests.RequestException:
            return

    def info(self, message: str, extra: dict[str, Any] | None = None) -> None:
        self._write("INFO", message, extra)

    def warning(self, message: str, extra: dict[str, Any] | None = None) -> None:
        self._write("WARNING", message, extra)

    def error(self, message: str, extra: dict[str, Any] | None = None) -> None:
        self._write("ERROR", message, extra)

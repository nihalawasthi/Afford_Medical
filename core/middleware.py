from __future__ import annotations

import time
from typing import Callable

from django.http import HttpRequest, HttpResponse

from core.custom_logger import CustomLogger


class RequestResponseLoggingMiddleware:
    """Logs all inbound requests and outbound responses."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response
        self.logger = CustomLogger("RequestResponseLoggingMiddleware")

    def __call__(self, request: HttpRequest) -> HttpResponse:
        start = time.perf_counter()
        self.logger.info(
            "request_received",
            {
                "method": request.method,
                "path": request.path,
                "query_string": request.META.get("QUERY_STRING", ""),
            },
        )

        response = self.get_response(request)

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        self.logger.info(
            "response_sent",
            {
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "latency_ms": elapsed_ms,
            },
        )
        return response

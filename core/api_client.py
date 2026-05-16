from __future__ import annotations

from typing import Any

import requests
from django.conf import settings

from core.custom_logger import CustomLogger
from core.evaluation_auth import EvaluationAuthProvider


class AffordAPIClient:
    def __init__(self) -> None:
        self.base_url = settings.AFFORD_API_BASE_URL.rstrip("/")
        self.timeout_seconds = 30
        self.logger = CustomLogger("AffordAPIClient")
        self.auth_provider = EvaluationAuthProvider()

    def get_json(self, endpoint: str) -> dict[str, Any]:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        self.logger.info("api_fetch_started", {"url": url})

        response = self._request(url=url)

        if response.status_code == 401 and not settings.AFFORD_AUTH_TOKEN.strip():
            self.auth_provider.invalidate_cached_token()
            self.logger.warning("api_auth_retry", {"url": url})
            response = self._request(url=url)

        if response.status_code != 200:
            error_message = f"status={response.status_code} body={response.text[:200]}"
            self.logger.error("api_fetch_failed", {"url": url, "error": error_message})
            raise RuntimeError(f"Failed to fetch {url}: {error_message}")

        self.logger.info("api_fetch_success", {"url": url})
        return response.json()

    def _request(self, url: str) -> requests.Response:
        headers = {"Accept": "application/json"}
        headers.update(self.auth_provider.authorization_header())
        try:
            response = requests.get(url, headers=headers, timeout=self.timeout_seconds)
        except requests.RequestException as exc:
            self.logger.error("api_network_error", {"url": url, "error": str(exc)})
            raise RuntimeError(f"Network error while fetching {url}: {exc}") from exc

        if response.status_code != 200:
            self.logger.warning(
                "api_fetch_non_200",
                {
                    "url": url,
                    "status_code": response.status_code,
                    "response_preview": response.text[:200],
                },
            )
        return response

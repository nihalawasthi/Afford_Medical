from __future__ import annotations

from datetime import datetime, timedelta, timezone
import threading

import requests
from django.conf import settings


class EvaluationAuthProvider:
    _lock = threading.Lock()
    _cached_access_token: str | None = None
    _cached_expiry: datetime | None = None

    def __init__(self) -> None:
        self.base_url = settings.AFFORD_API_BASE_URL.rstrip("/")
        self.timeout_seconds = 30

    @classmethod
    def invalidate_cached_token(cls) -> None:
        with cls._lock:
            cls._cached_access_token = None
            cls._cached_expiry = None

    def authorization_header(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.get_access_token()}"}

    def get_access_token(self) -> str:
        static_token = settings.AFFORD_AUTH_TOKEN.strip()
        if static_token:
            return static_token

        with self._lock:
            now = datetime.now(timezone.utc)
            if (
                self._cached_access_token
                and self._cached_expiry
                and self._cached_expiry > (now + timedelta(seconds=30))
            ):
                return self._cached_access_token

            auth_payload = self._build_auth_payload()
            response = requests.post(
                f"{self.base_url}/auth",
                json=auth_payload,
                timeout=self.timeout_seconds,
            )

            if response.status_code != 200:
                raise RuntimeError(
                    f"Authentication failed with status {response.status_code}: {response.text[:200]}"
                )

            body = response.json()
            access_token = body.get("access_token")
            if not access_token:
                raise RuntimeError("Authentication response did not contain access_token.")

            self._cached_access_token = str(access_token)

            expires_in_raw = body.get("expires_in")
            expiry = now + timedelta(minutes=20)
            try:
                if expires_in_raw is not None:
                    expiry = datetime.fromtimestamp(float(expires_in_raw), tz=timezone.utc)
            except (TypeError, ValueError):
                expiry = now + timedelta(minutes=20)

            self._cached_expiry = expiry
            return self._cached_access_token

    @staticmethod
    def _build_auth_payload() -> dict[str, str]:
        values = {
            "email": settings.AFFORD_EMAIL.strip(),
            "name": settings.AFFORD_NAME.strip(),
            "rollNo": settings.AFFORD_ROLL_NO.strip(),
            "accessCode": settings.AFFORD_ACCESS_CODE.strip(),
            "clientID": settings.AFFORD_CLIENT_ID.strip(),
            "clientSecret": settings.AFFORD_CLIENT_SECRET.strip(),
        }

        missing = [key for key, value in values.items() if not value]
        if missing:
            missing_str = ", ".join(missing)
            raise RuntimeError(
                f"Missing evaluation auth fields: {missing_str}. Set AFFORD_* environment variables."
            )

        return values

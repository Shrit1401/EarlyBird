from __future__ import annotations

import time
from typing import Any

import requests
from requests.exceptions import RequestException


class Http:
    def __init__(self, user_agent: str | None = None, timeout_s: int = 30):
        self.user_agent = user_agent or "EarlyBird/0.1"
        self.timeout_s = timeout_s

    def get(self, url: str, *, headers: dict[str, str] | None = None, params: dict[str, Any] | None = None) -> requests.Response:
        h = {"User-Agent": self.user_agent}
        if headers:
            h.update(headers)
        last_err: Exception | None = None
        for attempt in range(4):
            try:
                resp = requests.get(url, headers=h, params=params, timeout=self.timeout_s)
                resp.raise_for_status()
                return resp
            except RequestException as e:
                last_err = e
                if attempt >= 3:
                    raise
                backoff_sleep(attempt)
        raise last_err  # type: ignore[misc]

    def post(self, url: str, *, headers: dict[str, str] | None = None, json: Any | None = None) -> requests.Response:
        h = {"User-Agent": self.user_agent}
        if headers:
            h.update(headers)
        last_err: Exception | None = None
        for attempt in range(4):
            try:
                resp = requests.post(url, headers=h, json=json, timeout=self.timeout_s)
                resp.raise_for_status()
                return resp
            except RequestException as e:
                last_err = e
                if attempt >= 3:
                    raise
                backoff_sleep(attempt)
        raise last_err  # type: ignore[misc]


def backoff_sleep(attempt: int) -> None:
    # Simple exponential backoff with cap.
    time.sleep(min(2 ** attempt, 10))

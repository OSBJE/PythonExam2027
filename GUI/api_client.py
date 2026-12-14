"""The only place where the UI talks to the backend. Every call goes over HTTP to the Flask API."""

from datetime import date
from typing import Any

import httpx


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status

    @property
    def is_unauthorized(self) -> bool:
        return self.status == 401


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None, timeout: float = 20.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._timeout = timeout

    # ----- auth & profile -----

    def register(self, username: str, password: str, email: str) -> dict:
        return self._request(
            "POST",
            "/auth/register",
            json={"username": username, "password": password, "email": email},
        )

    def login(self, username: str, password: str) -> dict:
        return self._request(
            "POST", "/auth/login", json={"username": username, "password": password}
        )

    def me(self) -> dict:
        return self._request("GET", "/users/me")

    def update_profile(self, **changes: Any) -> dict:
        return self._request("PUT", "/users/me", json=changes)

    # ----- jumps -----

    def meta(self) -> dict:
        return self._request("GET", "/meta")

    def list_jumps(self, *, descending: bool = True, search: str = "") -> list[dict]:
        params = {"sort": "desc" if descending else "asc", "search": search}
        return self._request("GET", "/jumps", params=params)["jumps"]

    def latest_jump(self) -> dict | None:
        return self._request("GET", "/jumps/latest")["jump"]

    def next_jump_number(self) -> int:
        return self._request("GET", "/jumps/next-number")["next_number"]

    def create_jump(self, jump: dict) -> dict:
        return self._request("POST", "/jumps", json=jump)

    def get_jump(self, jump_id: int) -> dict:
        return self._request("GET", f"/jumps/{jump_id}")

    def rate_jump(self, jump_id: int, rating: str | None) -> dict:
        return self._request("PATCH", f"/jumps/{jump_id}/rating", json={"rating": rating})

    def share_text(self, jump_id: int) -> str:
        return self._request("GET", f"/jumps/{jump_id}/share")["text"]

    # ----- weather -----

    def weather(self, location: str, day: date) -> dict:
        return self._request(
            "GET", "/weather", params={"location": location, "date": day.isoformat()}
        )

    # ----- plumbing -----

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        try:
            response = httpx.request(
                method, self._base_url + path, headers=headers, timeout=self._timeout, **kwargs
            )
        except httpx.HTTPError as exc:
            raise ApiError(f"Cannot reach the API at {self._base_url}: {exc}") from exc
        if response.is_success:
            return response.json()
        try:
            message = response.json().get("message") or response.text
        except ValueError:
            message = response.text or response.reason_phrase
        raise ApiError(message, response.status_code)

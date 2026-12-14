"""Read-only client for an optional Containerlab API server."""

from __future__ import annotations

import json
import os
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


class ContainerlabError(RuntimeError):
    """Raised when the configured Containerlab API cannot be queried safely."""


class ContainerlabClient:
    """Authenticate for one request and read lab inventory only."""

    def __init__(self, environ: dict[str, str] | None = None) -> None:
        env = os.environ if environ is None else environ
        self.base_url = env.get("NETOPS_CLAB_API_URL", "").strip().rstrip("/")
        self.username = env.get("NETOPS_CLAB_USERNAME", "")
        self.password = env.get("NETOPS_CLAB_PASSWORD", "")
        self.timeout = 5.0
        self._validate_configuration()

    def _validate_configuration(self) -> None:
        if not self.base_url:
            return
        parsed = urlsplit(self.base_url)
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in local_hosts
        ):
            raise ContainerlabError("Containerlab URL must use HTTPS (HTTP is allowed only on localhost).")
        if not parsed.hostname or parsed.username or parsed.password:
            raise ContainerlabError("Containerlab URL must contain a host and no embedded credentials.")
        if parsed.query or parsed.fragment:
            raise ContainerlabError("Containerlab URL must not contain a query string or fragment.")
        if not self.username or not self.password:
            raise ContainerlabError("Containerlab API username and password are not configured.")

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.username and self.password)

    def _request(self, path: str, *, method: str = "GET", payload: dict | None = None,
                 token: str | None = None) -> dict | list:
        headers = {"Accept": "application/json"}
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        context = ssl.create_default_context()
        try:
            with urlopen(request, timeout=self.timeout, context=context) as response:
                body = response.read(1_000_001)
        except HTTPError as exc:
            if exc.code in {401, 403}:
                raise ContainerlabError("Containerlab authentication failed or access was denied.") from exc
            raise ContainerlabError(f"Containerlab API returned HTTP {exc.code}.") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise ContainerlabError("Could not reach the configured Containerlab API server.") from exc
        if len(body) > 1_000_000:
            raise ContainerlabError("Containerlab API response exceeded the 1 MB safety limit.")
        try:
            result = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ContainerlabError("Containerlab API returned an invalid JSON response.") from exc
        if not isinstance(result, (dict, list)):
            raise ContainerlabError("Containerlab API returned an unexpected response format.")
        return result

    def list_labs(self) -> list[dict[str, str]]:
        if not self.configured:
            raise ContainerlabError("Containerlab connection is not configured.")
        login = self._request(
            "/login", method="POST",
            payload={"username": self.username, "password": self.password},
        )
        token = login.get("token") if isinstance(login, dict) else None
        if not isinstance(token, str) or not token:
            raise ContainerlabError("Containerlab login response did not contain an access token.")
        response = self._request("/api/v1/labs", token=token)
        raw_labs = response if isinstance(response, list) else response.get("labs", [])
        if not isinstance(raw_labs, list):
            raise ContainerlabError("Containerlab lab inventory has an unexpected format.")
        labs = []
        for item in raw_labs[:100]:
            if not isinstance(item, dict):
                continue
            name = item.get("name") or item.get("lab_name") or item.get("topology_file") or item.get("id")
            if not isinstance(name, str):
                continue
            status = item.get("status") or item.get("state") or "unknown"
            labs.append({
                "name": name[:160],
                "status": str(status)[:40],
            })
        return labs

    def status(self) -> dict:
        if not self.base_url:
            return {
                "provider": "containerlab",
                "configured": False,
                "connected": False,
                "message": "Add NETOPS_CLAB_API_URL, NETOPS_CLAB_USERNAME and NETOPS_CLAB_PASSWORD to the backend environment.",
                "labs": [],
            }
        try:
            labs = self.list_labs()
        except ContainerlabError as exc:
            return {
                "provider": "containerlab",
                "configured": self.configured,
                "connected": False,
                "message": str(exc),
                "labs": [],
            }
        return {
            "provider": "containerlab",
            "configured": True,
            "connected": True,
            "message": "Connected. Read-only lab inventory retrieved.",
            "labs": labs,
        }

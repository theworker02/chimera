"""Chimera Python SDK — thin async client for the management REST API."""

from __future__ import annotations

from string import hexdigits
from typing import Any
from urllib.parse import quote

import httpx


def _to_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        if len(data) % 2 or any(c not in hexdigits for c in data):
            raise ValueError("expected an even number of hexadecimal digits")
        return data
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("expected binary data or a hexadecimal string")
    return data.hex()


class ChimeraClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:7600",
        auth: str = "admin:ops",
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.auth = auth
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {auth}"},
            timeout=timeout,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "ChimeraClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.aclose()

    async def health(self) -> dict[str, Any]:
        r = await self._client.get("/health")
        r.raise_for_status()
        return r.json()

    async def cluster(self) -> dict[str, Any]:
        r = await self._client.get("/v1/cluster")
        r.raise_for_status()
        return r.json()

    async def submit_intent(self, declaration: str) -> dict[str, Any]:
        r = await self._client.post("/v1/intents", json={"declaration": declaration})
        r.raise_for_status()
        return r.json()

    async def list_intents(self) -> list[dict[str, Any]]:
        r = await self._client.get("/v1/intents")
        r.raise_for_status()
        return r.json()

    async def pin_asset(self, name: str, data: bytes) -> dict[str, Any]:
        r = await self._client.post(
            "/v1/assets",
            json={"name": name, "data_hex": data.hex()},
        )
        r.raise_for_status()
        return r.json()

    async def list_assets(self) -> list[dict[str, Any]]:
        r = await self._client.get("/v1/assets")
        r.raise_for_status()
        return r.json()

    async def get_asset(self, name: str) -> dict[str, Any]:
        if not name:
            raise ValueError("asset name cannot be empty")
        segment = quote(name, safe="")
        if name in (".", ".."):
            segment = segment.replace(".", "%2E")
        r = await self._client.get(f"/v1/assets/{segment}")
        r.raise_for_status()
        return r.json()

    async def list_functions(self, tenant: str = "demo") -> list[dict[str, Any]]:
        """List the functions deployed for one tenant."""
        r = await self._client.get("/v1/functions", params={"tenant": tenant})
        r.raise_for_status()
        return r.json()

    async def deploy_function(
        self,
        tenant: str,
        name: str,
        wasm: bytes | str,
        *,
        memory_mib: int | None = None,
        fuel: int | None = None,
    ) -> dict[str, Any]:
        """Deploy a Wasm module, leaving unspecified limits to the gateway."""
        body: dict[str, Any] = {
            "tenant": tenant,
            "name": name,
            "wasm_hex": _to_hex(wasm),
        }
        for field, value in (("memory_mib", memory_mib), ("fuel", fuel)):
            if value is None:
                continue
            if type(value) is not int or not 0 <= value < 2**64:
                raise ValueError(f"{field} must be an unsigned 64-bit integer")
            body[field] = value
        r = await self._client.post("/v1/functions", json=body)
        r.raise_for_status()
        return r.json()

    async def invoke_function(
        self,
        tenant: str,
        name: str,
        data: bytes | str = b"",
        *,
        priority: int | None = None,
    ) -> dict[str, Any]:
        """Run a function and return output_hex, fuel_used, peer and duration_ms."""
        if priority is None:
            priority = 0
        if type(priority) is not int or not 0 <= priority <= 255:
            raise ValueError("priority must be an integer from 0 to 255")
        r = await self._client.post(
            "/v1/functions/invoke",
            json={
                "tenant": tenant,
                "function": name,
                "input_hex": _to_hex(data),
                "priority": priority,
            },
        )
        r.raise_for_status()
        return r.json()

    async def scale_function(
        self, tenant: str, name: str, instances: int
    ) -> dict[str, Any]:
        """Set the instance count. The gateway keeps at least one instance."""
        if type(instances) is not int or not 1 <= instances <= 2**32 - 1:
            raise ValueError("instances must be a positive 32-bit unsigned integer")
        r = await self._client.post(
            "/v1/functions/scale",
            json={"tenant": tenant, "name": name, "instances": instances},
        )
        r.raise_for_status()
        return r.json()

    async def function_logs(self) -> list[str]:
        """Return recent gateway log lines across tenants, oldest first."""
        r = await self._client.get("/v1/functions/logs")
        r.raise_for_status()
        return r.json()["lines"]

    async def issue_token(
        self,
        role: str = "operator",
        ttl_secs: int = 3600,
        node_hint: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"role": role, "ttl_secs": ttl_secs}
        if node_hint is not None:
            body["node_hint"] = node_hint
        r = await self._client.post("/v1/tokens", json=body)
        r.raise_for_status()
        return r.json()

    async def metrics_text(self) -> str:
        r = await self._client.get("/metrics")
        r.raise_for_status()
        return r.text

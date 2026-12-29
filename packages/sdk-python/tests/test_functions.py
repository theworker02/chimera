import json
import unittest
from functools import partial
from unittest.mock import patch

import httpx

from chimera_sdk import ChimeraClient


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.requests = []
        self.response = httpx.Response(200, json={})

        def handle(request):
            self.assertEqual(request.headers["Authorization"], "Bearer test-token")
            self.requests.append(request)
            return self.response

        factory = partial(httpx.AsyncClient, transport=httpx.MockTransport(handle))
        with patch("chimera_sdk.httpx.AsyncClient", factory):
            self.client = ChimeraClient("https://mesh.test/", auth="test-token")
        self.addAsyncCleanup(self.client.aclose)

    def assert_post(self, path, body):
        (request,) = self.requests
        self.assertEqual(request.method, "POST")
        self.assertEqual(request.url, httpx.URL("https://mesh.test" + path))
        self.assertEqual(json.loads(request.content), body)

    async def test_asset_name_is_one_path_segment(self):
        for name, segment in [
            ("a/b ?#%2Fé", b"a%2Fb%20%3F%23%252F%C3%A9"),
            (".", b"%2E"),
            ("..", b"%2E%2E"),
        ]:
            with self.subTest(name=name):
                await self.client.get_asset(name)
                self.assertEqual(
                    self.requests[-1].url.raw_path, b"/v1/assets/" + segment
                )
        with self.assertRaises(ValueError):
            await self.client.get_asset("")

    async def test_optional_node_hint(self):
        await self.client.issue_token()
        await self.client.issue_token(node_hint="")
        self.assertNotIn("node_hint", json.loads(self.requests[0].content))
        self.assertEqual(json.loads(self.requests[1].content)["node_hint"], "")

    async def test_deploy_leaves_limits_to_server(self):
        result = {
            "tenant": "demo",
            "name": "add1",
            "wasm_hash": "ab" * 32,
            "instances": 1,
        }
        self.response = httpx.Response(200, json=result)
        self.assertEqual(
            await self.client.deploy_function("demo", "add1", b"\x00asm"), result
        )
        self.assert_post(
            "/v1/functions",
            {
                "tenant": "demo",
                "name": "add1",
                "wasm_hex": "0061736d",
            },
        )

    async def test_deploy_with_limits(self):
        await self.client.deploy_function("a", "f", b"\xff", memory_mib=2, fuel=1000000)
        self.assert_post(
            "/v1/functions",
            {
                "tenant": "a",
                "name": "f",
                "wasm_hex": "ff",
                "memory_mib": 2,
                "fuel": 1000000,
            },
        )

    async def test_explicit_zero_and_omitted_limits(self):
        await self.client.deploy_function("a", "f", "00FF", memory_mib=None, fuel=0)
        self.assert_post(
            "/v1/functions",
            {
                "tenant": "a",
                "name": "f",
                "wasm_hex": "00FF",
                "fuel": 0,
            },
        )

    async def test_invalid_deployment_limits(self):
        for field in ("memory_mib", "fuel"):
            for value in (-1, 2**64, True, 1.5):
                with (
                    self.subTest(field=field, value=value),
                    self.assertRaisesRegex(ValueError, field),
                ):
                    await self.client.deploy_function("a", "f", b"", **{field: value})
        self.assertEqual(self.requests, [])

    async def test_list_escapes_tenant(self):
        functions = [{"name": "add1", "instances": 2}]
        self.response = httpx.Response(200, json=functions)
        tenant = "a + b&other=1/#%é"
        self.assertEqual(await self.client.list_functions(tenant), functions)
        (request,) = self.requests
        self.assertEqual(request.method, "GET")
        self.assertEqual(request.url.path, "/v1/functions")
        self.assertEqual(dict(request.url.params), {"tenant": tenant})

    async def test_invoke_preserves_metadata(self):
        result = {
            "output_hex": "2a000000",
            "fuel_used": 4,
            "peer": "p",
            "duration_ms": 1,
        }
        self.response = httpx.Response(200, json=result)
        actual = await self.client.invoke_function(
            "demo", "add1", b"\x29\x00\xff", priority=255
        )
        self.assertEqual(actual, result)
        self.assert_post(
            "/v1/functions/invoke",
            {
                "tenant": "demo",
                "function": "add1",
                "input_hex": "2900ff",
                "priority": 255,
            },
        )

    async def test_invoke_defaults(self):
        await self.client.invoke_function("demo", "f")
        self.assert_post(
            "/v1/functions/invoke",
            {
                "tenant": "demo",
                "function": "f",
                "input_hex": "",
                "priority": 0,
            },
        )

    async def test_invoke_hex_and_literal_json_names(self):
        await self.client.invoke_function("a/b", "f?#", "00aB", priority=None)
        self.assert_post(
            "/v1/functions/invoke",
            {
                "tenant": "a/b",
                "function": "f?#",
                "input_hex": "00aB",
                "priority": 0,
            },
        )

    async def test_invalid_hex_is_rejected_before_sending(self):
        for data in ("f", "0x00", "00  ff", "zz"):
            with self.assertRaises(ValueError):
                await self.client.invoke_function("demo", "f", data)
        with self.assertRaises(TypeError):
            await self.client.deploy_function("demo", "f", 1.5)
        self.assertEqual(self.requests, [])

    async def test_scale(self):
        result = {"ok": True, "instances": 3}
        self.response = httpx.Response(200, json=result)
        self.assertEqual(await self.client.scale_function("demo", "f", 3), result)
        self.assert_post(
            "/v1/functions/scale", {"tenant": "demo", "name": "f", "instances": 3}
        )

    async def test_invalid_values_do_not_send_requests(self):
        for priority in (-1, 256, False, 0.5):
            with self.assertRaises(ValueError):
                await self.client.invoke_function("demo", "f", priority=priority)
        for count in (0, -1, 2**32, True, 1.5):
            with self.assertRaises(ValueError):
                await self.client.scale_function("demo", "f", count)
        self.assertEqual(self.requests, [])

    async def test_logs(self):
        self.response = httpx.Response(200, json={"lines": ["first", "second"]})
        self.assertEqual(await self.client.function_logs(), ["first", "second"])
        (request,) = self.requests
        self.assertEqual(request.method, "GET")
        self.assertEqual(request.url.path, "/v1/functions/logs")

    async def test_non_json_errors_preserve_status_and_body(self):
        for status, call, args in [
            (400, self.client.deploy_function, ("demo", "f", b"bad")),
            (400, self.client.invoke_function, ("demo", "missing")),
            (401, self.client.list_functions, ()),
            (403, self.client.function_logs, ()),
        ]:
            self.response = httpx.Response(status, text="request failed")
            with (
                self.subTest(call=call),
                self.assertRaises(httpx.HTTPStatusError) as error,
            ):
                await call(*args)
            self.assertEqual(error.exception.response.status_code, status)
            self.assertEqual(error.exception.response.text, "request failed")

    async def test_permission_error(self):
        self.response = httpx.Response(403)
        with self.assertRaises(httpx.HTTPStatusError) as error:
            await self.client.scale_function("demo", "f", 2)
        self.assertEqual(error.exception.response.status_code, 403)

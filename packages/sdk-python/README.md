# sdk-python

[![Workspace checks](https://img.shields.io/github/actions/workflow/status/theworker02/chimera/ci.yml?branch=main&style=flat-square&label=workspace%20CI)](https://github.com/theworker02/chimera/actions/workflows/ci.yml)
[![Chimera documentation](https://img.shields.io/badge/docs-handbook-126D72?style=flat-square)](https://theworker02.github.io/chimera/book/)

Async Python client for the Chimera management API.

```bash
pip install -e .
```

## Manage Wasm functions

With a running management API and a token authorized for these operations,
set `CHIMERA_TOKEN` and place a compiled `add1.wasm` in the current directory.
This example assumes a module exporting `run(i32) -> i32` that adds one,
like the gateway's `demo_add1_wasm` fixture.

```python
import asyncio
import os
from pathlib import Path

from chimera_sdk import ChimeraClient


async def main():
    wasm = Path("add1.wasm").read_bytes()
    async with ChimeraClient(auth=os.environ["CHIMERA_TOKEN"]) as client:
        await client.deploy_function("demo", "add1", wasm, memory_mib=2, fuel=1_000_000)
        print(await client.list_functions("demo"))
        result = await client.invoke_function("demo", "add1", bytes([41]))
        output = bytes.fromhex(result["output_hex"])
        print(int.from_bytes(output, "little", signed=True))  # 42
        print(result["peer"], result["fuel_used"], result["duration_ms"])
        await client.scale_function("demo", "add1", 2)
        for line in await client.function_logs():
            print(line)


asyncio.run(main())
```

- Deployment and invocation accept bytes or an even-length hexadecimal
  string without spaces or a `0x` prefix.
- Omit `memory_mib` and `fuel` or pass `None` to use the server defaults
  (16 MiB and 5,000,000 fuel). Explicit unsigned 64-bit values, including
  zero, are sent as given. The gateway enforces minimums of 1 MiB and 1,000 fuel.
- `list_functions()` defaults to tenant `demo`. Logs cover all tenants on the
  gateway and return up to 100 lines, oldest first.
- Invocation defaults to empty input. Priority ranges from 0 to 255 and
  defaults to 0 when omitted or set to `None`. The module determines how
  to interpret the output.
- Scaling requires `ManageNodes` and a positive instance count. The gateway
  keeps at least one instance, so the SDK rejects zero.
- Invalid hex, limits, priority or instance counts raise `ValueError` before
  sending a request. HTTP errors raise `httpx.HTTPStatusError`. Inspect
  `exc.response.status_code` and `exc.response.text` for details.

Run the offline tests from `packages/sdk-python` with
`python -m unittest discover -s tests -v`.

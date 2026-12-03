# Tala API Python client

Typed sync and async Python bindings generated from Tala's public OpenAPI contract.
Tala's separate MCP transport is intentionally not exposed by this package.

## Install from the package index

```bash
uv add --index https://pypi.org/simple tala-api-client
```

For a persistent named index, add this to your project's `pyproject.toml`:

```toml
[[tool.uv.index]]
name = "oripoto"
url = "https://pypi.org/simple"
explicit = true

[tool.uv.sources]
tala-api-client = { index = "oripoto" }
```

Then run `uv add tala-api-client`.

## Use

Direct REST clients authenticate with a managed API token. Create a named token
in Tala Settings and pass it to `AuthenticatedClient`, which sends the
`Authorization: Bearer ...` header described by the OpenAPI `HTTPBearer`
security scheme:

```python
from tala_api_client import AuthenticatedClient
from tala_api_client.api.account import get_context
from tala_api_client.api.habits import list_habits

client = AuthenticatedClient(base_url="https://tala.example.com", token="tala_your-token")

context = get_context.sync(client=client)
habits = list_habits.sync(client=client)
```

Use the plain `Client` (no token) only when Tala's trusted access proxy
authenticates the caller by its socket peer address (the request Host does not
matter):

```python
from tala_api_client import Client

client = Client(base_url="https://tala.example.com")
context = get_context.sync(client=client)
```

Every operation provides `sync`, `sync_detailed`, `asyncio`, and `asyncio_detailed` functions.
Generated models are available from `tala_api_client.models`.

## Contract and releases

`openapi.json` is the canonical SDK contract. CI fails if the live FastAPI schema, the snapshot,
and generated source differ. A push to `main` that changes the snapshot automatically publishes a
new calendar-versioned `tala-api-client` release to the Python package index. Tala Git
tags use `vYYYY.MM.DD`, then `-1`, `-2`, and so on; Python metadata uses the PEP 440 equivalents
`YYYY.MM.DD`, then `.post1`, `.post2`, and so on.

Regenerate locally with:

```bash
bun run client:generate
```

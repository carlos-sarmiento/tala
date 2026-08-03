# Tala Python API client

`tala-api-client` is the generated, typed Python SDK for Tala's public HTTP API. The import
package is `tala_api_client`. Tala's separate MCP transport is intentionally excluded from the
OpenAPI contract and this SDK.

## Install

```bash
uv add --index https://pypi.org/simple tala-api-client
```

Projects that use a package index regularly should configure a named explicit index:

```toml
[[tool.uv.index]]
name = "oripoto"
url = "https://pypi.org/simple"
explicit = true

[tool.uv.sources]
tala-api-client = { index = "oripoto" }
```

## Basic use

Direct REST clients authenticate with a managed API token. Create a named token
in Tala Settings and pass it to `AuthenticatedClient`; the token is sent as the
`Authorization: Bearer ...` header described by the OpenAPI `HTTPBearer`
security scheme:

```python
from tala_api_client import AuthenticatedClient
from tala_api_client.api.account import get_context
from tala_api_client.api.habits import list_habits

client = AuthenticatedClient(
    base_url="https://tala.example.com",
    token="tala_your-token",
    raise_on_unexpected_status=True,
)
context = get_context.sync(client=client)
habits = list_habits.sync(client=client)
```

Use the unauthenticated `Client` only when Tala's trusted access proxy
authenticates the caller by network and Host (for example, a script running
inside the trusted network); such requests carry no token:

```python
from tala_api_client import Client

client = Client(base_url="https://tala.example.com")
context = get_context.sync(client=client)
```

Every generated operation exposes:

- `sync`: parsed blocking result;
- `sync_detailed`: blocking response with status, headers, content, and parsed result;
- `asyncio`: parsed asynchronous result;
- `asyncio_detailed`: detailed asynchronous response.

Models are exported from `tala_api_client.models`. The contract SHA used for generation is
available as `tala_api_client.contract.OPENAPI_SHA256`.

## Contract lifecycle

The release invariant is: **every OpenAPI contract change produces a new client version**.

1. `scripts/export-openapi.py` serializes `app.openapi()` with stable ordering.
2. `packages/python-client/openapi.json` is the canonical committed snapshot.
3. `scripts/generate-python-client.sh` uses pinned `openapi-python-client==0.29.0` templates.
4. The verification workflow regenerates everything and fails on any snapshot or source drift.
5. A push to `main` that changes the snapshot triggers `publish-python-client.yml`.
6. The workflow selects `vYYYY.MM.DD` for the first release of a Chicago-local day, then
   `vYYYY.MM.DD-1`, `-2`, and so on for later releases that day.
7. The Python distribution uses the PEP 440 equivalent: `YYYY.MM.DD`, then
   `YYYY.MM.DD.1`, `.2`, and so on.
8. The workflow builds wheel and sdist artifacts, publishes them to
   `https://upload.pypi.org/legacy/`, and tags the commit.

If a calendar tag already points at the workflow commit, retries reuse it
even on a later day. Python registries normalize zero-padded release
segments, so registry UIs may display `2026.7.12.1` even though the Tala
release tag is exactly `v2026.07.12-1`. The workflow uses the repository's
`PACKAGE_PUSH_TOKEN` secret.

## Making an API change

After changing routes, parameters, response models, descriptions, or any other OpenAPI-visible
surface, run:

```bash
bun run client:generate
bun run client:test
git add packages/python-client
```

Do not manually edit generated files. If a client-only fix is needed without a contract change,
use the workflow's manual dispatch after updating the generator or package configuration.

# Tala Python API client

`tala-api-client` is the generated, typed Python SDK for Tala's public HTTP API. The import
package is `tala_api_client`. Tala's separate MCP transport is intentionally excluded from the
OpenAPI contract and this SDK.

## Install

The client is published to PyPI as `tala-api-client` (the `tala` name on PyPI
belongs to an unrelated project):

```bash
uv add tala-api-client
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
authenticates the caller by its socket peer address (the request Host does not
matter); such requests carry no token:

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
4. The CI workflow regenerates everything and fails on any snapshot or source drift.
5. A maintainer cuts a release by pushing a calendar tag. The first release of a
   Chicago-local day is `vYYYY.MM.DD`, then `vYYYY.MM.DD-1`, `-2`, and so on.
   `scripts/calendar_release.py` selects the next tag:

   ```bash
   git fetch --tags
   uv run --no-project python scripts/calendar_release.py \
     --date "$(TZ=America/Chicago date +%F)" --tags-file <(git tag --list 'v*')
   scripts/tag-calendar-release.sh vYYYY.MM.DD
   ```

6. The tag runs the CI workflow, which verifies the tree, then publishes the
   version-stamped container image and the Python client. The Python
   distribution uses the PEP 440 equivalent: `YYYY.MM.DD`, then
   `YYYY.MM.DD.1`, `.2`, and so on.
7. The client is uploaded to PyPI with
   [trusted publishing](https://docs.pypi.org/trusted-publishers/) from the
   `pypi` GitHub environment; no API token is stored in the repository.

Python registries normalize zero-padded release segments, so PyPI may display
`2026.7.12.1` even though the Tala release tag is exactly `v2026.07.12-1`.
The workflow can also be started manually (`workflow_dispatch`) on an existing
calendar tag to retry a failed publish.

## Making an API change

After changing routes, parameters, response models, descriptions, or any other OpenAPI-visible
surface, run:

```bash
bun run client:generate
bun run client:test
git add packages/python-client
```

Do not manually edit generated files. A client-only fix without a contract change is released
the same way, by pushing a new calendar tag.

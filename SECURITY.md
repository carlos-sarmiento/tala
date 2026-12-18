# Security policy

Tala stores private behavioural and health-adjacent data, so security reports are welcome.

## Reporting a vulnerability

Report vulnerabilities privately through GitHub private vulnerability reporting:

<https://github.com/carlos-sarmiento/tala/security/advisories/new>

Please do not open public issues, discussions, or pull requests for security bugs.

Include what you can of the affected version or commit, the component (API, web client,
MCP endpoint, Python client, Home Assistant integration, or container image), steps to
reproduce, and the impact you expect. You will get a reply in the advisory thread, and the
fix and advisory will be published once a patched release is available.

## Supported versions

Only the latest release and the `main` branch receive security fixes.

## Deployment assumptions

Tala's security model assumes the deployment contract in
[docs/deployment.md](docs/deployment.md): the app is reachable only through an
authenticating reverse proxy, and `auth.trusted_proxies` names only that proxy's exact
address. Reports that depend on breaking those assumptions are still useful if the
documentation makes the unsafe configuration easy to reach.

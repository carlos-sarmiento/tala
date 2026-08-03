from __future__ import annotations

import os

# The checked-in package version is a placeholder (0.0.0). The real, honest
# version is stamped into the image at build time (Dockerfile ARG TALA_VERSION →
# ENV TALA_APP_VERSION) and mirrors the calendar tag published for a release.
# Outside a stamped build — local dev, tests — it reports "dev".
APP_VERSION = os.environ.get("TALA_APP_VERSION", "dev")

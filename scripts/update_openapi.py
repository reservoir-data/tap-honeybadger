#!/usr/bin/env python

"""Update the bundled OpenAPI document from the Honeybadger docs.

Copyright (c) 2026 Edgar Ramírez-Mondragón
"""

from __future__ import annotations

import json
import logging
import pathlib
import sys
import urllib.error
import urllib.request

OPENAPI_URL = "https://docs.honeybadger.io/api/v3/openapi.json"
PATH = pathlib.Path("src/tap_honeybadger/openapi.json")

logging.basicConfig(format="%(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger()


def main() -> None:
    """Update the OpenAPI document from the Honeybadger docs."""
    logger.info("Updating OpenAPI document from %s", OPENAPI_URL)
    try:
        with urllib.request.urlopen(OPENAPI_URL, timeout=60) as response:
            spec = json.load(response)
    except urllib.error.URLError as e:
        logger.error("Failed to fetch OpenAPI document: %s", e.reason)  # noqa: TRY400
        sys.exit(1)

    content = json.dumps(spec, indent=2, ensure_ascii=False) + "\n"
    PATH.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()

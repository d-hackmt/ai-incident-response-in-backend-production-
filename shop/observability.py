"""Logging for the shop.

Each log line is a small JSON message, like {"severity": "ERROR", "message": "..."}.
Google Cloud reads it and knows how serious each line is, so we can search
"show me only the errors".

We don't count requests ourselves. Cloud Run already counts every request
and how long it took, for free.
"""

import json
import logging
import sys


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({"severity": record.levelname, "message": record.getMessage()})


def setup_logging(debug: bool) -> logging.Logger:
    """Libraries stay quiet. DEBUG=true only makes OUR shop code talk more."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    log = logging.getLogger("shop-api")
    log.setLevel(logging.DEBUG if debug else logging.INFO)
    return log

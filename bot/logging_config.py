"""Sets up the logger every other module in this project writes to.

The goal is a durable audit trail on disk (every request, response, and
error) without flooding the terminal while someone is running the CLI
interactively.
"""

import logging
import logging.handlers
import re
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
LOG_FILE = LOG_DIR / "trading_bot.log"

# Secrets can show up in log messages in two different shapes:
#   1. A urlencoded query string, e.g. "...&signature=abc123&..."
#   2. A Python dict repr, e.g. "{'signature': 'abc123', ...}" - this is
#      what our API client actually logs, since it passes a params dict
#      straight into %s formatting.
# Both are redacted so a secret can never slip through either way.
_QUERY_STRING_SECRET = re.compile(
    r"(?i)\b(apikey|api_key|api_secret|secret|signature)=([^&\s,'\"}]+)"
)
_DICT_REPR_SECRET = re.compile(
    r"(?i)(['\"](?:apikey|api_key|api_secret|secret|signature)['\"]\s*:\s*)(['\"])(.*?)\2"
)


class RedactSecretsFilter(logging.Filter):
    """Masks API keys/secrets/signatures before a record is written out.

    Note: logger.info("...%s...", value) formats lazily - record.msg is
    just the raw "...%s..." template at filter time, the real value only
    gets substituted in later by the Formatter. Calling record.getMessage()
    forces that substitution early so we redact the text that will actually
    be written, not the template. record.args is cleared afterwards so the
    Formatter doesn't try to re-apply %-formatting to the redacted string.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        message = _QUERY_STRING_SECRET.sub(r"\1=***REDACTED***", message)
        message = _DICT_REPR_SECRET.sub(r"\1\2***REDACTED***\2", message)
        record.msg = message
        record.args = ()
        return True


def setup_logging(console_level: int = logging.WARNING) -> logging.Logger:
    """Configure (once) and return the shared "trading_bot" logger.

    File handler: INFO and above, rotated at 1 MB with 3 backups kept.
    Console handler: WARNING and above only, so a normal successful run
    doesn't spam the terminal with request/response noise - that detail
    still lives in the log file for anyone who needs to dig in.
    """
    logger = logging.getLogger("trading_bot")

    if logger.handlers:
        # Already wired up (e.g. setup_logging called more than once
        # in the same process) - avoid duplicate handlers/log lines.
        return logger

    logger.setLevel(logging.INFO)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    redactor = RedactSecretsFilter()

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(redactor)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(redactor)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False  # don't also hand records to the root logger

    return logger

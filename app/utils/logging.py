"""
Structured logging utilities with correlation ID support.

Usage:
    from app.utils.logging import set_correlation_id, get_correlation_id

    # At the start of a pipeline run:
    set_correlation_id(run.uuid)

    # All subsequent log calls from any module will include:
    #   "correlation_id": "<run-uuid>"
    #
    # Clear at end of request:
    set_correlation_id(None)
"""

import logging
import threading

# Thread-local storage so concurrent requests don't bleed correlation IDs
_local = threading.local()


def set_correlation_id(correlation_id: str | None) -> None:
    """Set the correlation ID for the current thread."""
    _local.correlation_id = correlation_id or "-"


def get_correlation_id() -> str:
    """Return the current thread's correlation ID, or '-' if unset."""
    return getattr(_local, "correlation_id", "-")


class CorrelationIdFilter(logging.Filter):
    """
    Injects `correlation_id` into every LogRecord so the formatter can
    include it without each logger having to pass it explicitly.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = get_correlation_id()
        return True


def configure_logging(debug: bool = False) -> None:
    """
    Attach the CorrelationIdFilter to the root logger so every handler
    receives a `correlation_id` field on every record.
    """
    root = logging.getLogger()
    # Avoid adding duplicate filters on repeated calls (e.g. in tests)
    if not any(isinstance(f, CorrelationIdFilter) for f in root.filters):
        root.addFilter(CorrelationIdFilter())

    level = logging.DEBUG if debug else logging.INFO
    root.setLevel(level)

    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                fmt=(
                    '{"time": "%(asctime)s", "level": "%(levelname)s", '
                    '"logger": "%(name)s", "correlation_id": "%(correlation_id)s", '
                    '"message": "%(message)s"}'
                ),
                datefmt="%Y-%m-%dT%H:%M:%SZ",
            )
        )
        root.addHandler(handler)

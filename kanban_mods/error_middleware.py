"""Unified error handling middleware — kanban_mods.

Decorator safe_endpoint: wrap handler, log traceback, return JSON error.
"""
import functools
import json
import logging
import sys
import time
import traceback

_log = logging.getLogger("kanban_mods.error_middleware")
_log.setLevel(logging.INFO)
if not _log.handlers:
    _handler = logging.FileHandler("/tmp/kanban_errors.log")
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    _log.addHandler(_handler)


def safe_endpoint(
    func,
    endpoint_label: str = "",
    error_code_map: "dict | None" = None,
):
    """Decorator: wrap endpoint handler dengan error handling terpusat.

    Handler asli signature:
        def handler(self, req) -> (json_obj, http_code)
        atau def handler(self) -> (json_obj, http_code)

    Jika handler raise exception:
        - Log traceback ke /tmp/kanban_errors.log
        - Return ({"ok": False, "error": str, "code": int, "ts": ms}, 500)

    Args:
        func: handler asli.
        endpoint_label: label untuk log (default: nama fungsi).
        error_code_map: {exception_type: http_code} custom mapping.
    """
    label = endpoint_label or func.__name__
    code_map = error_code_map or {}

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        t0 = time.time()
        try:
            result = func(*args, **kwargs)
            elapsed_ms = int((time.time() - t0) * 1000)
            # Jika handler return (obj, code) tuple, pass-through
            if isinstance(result, tuple) and len(result) == 2:
                obj, code = result
                _log.debug("[%s] %d (%dms)", label, code, elapsed_ms)
                return obj, code
            # Jika handler return obj saja, wrap dengan 200
            _log.debug("[%s] 200 (%dms)", label, elapsed_ms)
            return result, 200
        except Exception as e:
            elapsed_ms = int((time.time() - t0) * 1000)
            # Custom code mapping
            http_code = 500
            for exc_type, code in code_map.items():
                if isinstance(e, exc_type):
                    http_code = code
                    break
            # Fallback: ValueError → 400
            if http_code == 500 and isinstance(e, (ValueError, KeyError)):
                http_code = 400
            _log.error(
                "[%s] %s (%dms): %s\n%s",
                label, type(e).__name__, elapsed_ms, e,
                traceback.format_exc(),
            )
            return (
                {
                    "ok": False,
                    "error": str(e),
                    "code": http_code,
                    "ts": int(time.time()),
                    "endpoint": label,
                },
                http_code,
            )

    return wrapper


def log_exception(context: str = "unlabeled"):
    """Log exception terakhir ke /tmp/kanban_errors.log + return context string."""
    exc = sys.exc_info()[1]
    _log.error("[%s] %s: %s\n%s", context, type(exc).__name__, exc, traceback.format_exc())
    return context

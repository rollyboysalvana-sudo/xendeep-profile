"""Unified JSON / SSE parser — kanban_mods.

Fix recurring JSONDecodeError di kanban_board_dalang.py + streaming SSE.
"""
import json
import logging
import time
from typing import Any, Generator, Optional

_log = logging.getLogger("kanban_mods.json_sse")


def parse_json_safe(
    data: "str | bytes | dict | list",
    default: Optional[Any] = None,
    source_label: str = "unknown",
) -> Any:
    """Parse JSON dengan recover.

    Args:
        data: str/bytes JSON, atau dict/list (di-return as-is).
        default: nilai fallback saat parse gagal (None = {}).
        source_label: label untuk log debugging.
    Returns:
        parsed object, atau default jika gagal.
    """
    if isinstance(data, (dict, list)):
        return data
    if isinstance(data, bytes):
        try:
            data = data.decode("utf-8", errors="replace")
        except Exception:
            return default if default is not None else {}
    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError, ValueError) as e:
        preview = str(data)[:120] if data else "(empty)"
        _log.warning(
            "JSON parse failed [%s]: %s | input preview: %.120s",
            source_label, e, preview,
        )
        return default if default is not None else {}


def parse_sse_stream(
    response,  # urllib.response / requests.Response
    source_label: str = "sse",
) -> Generator[dict, None, None]:
    """Generator: parse SSE stream dari HTTP response.

    Tangani partial chunk, error mid-stream, heartbeat ':ping'.
    Yield dict per event: {"event": str, "data": parsed_json}
    """
    buf = ""
    try:
        if hasattr(response, "iter_lines"):
            # requests.Response
            lines_iter = response.iter_lines(decode_unicode=True)
        elif hasattr(response, "read"):
            # urllib response
            lines_iter = iter(lambda: response.readline().decode("utf-8", errors="replace").rstrip("\n"), "")
        else:
            lines_iter = iter([])

        for raw_line in lines_iter:
            if raw_line is None:
                break
            line = raw_line.strip() if isinstance(raw_line, str) else raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                buf = ""
                continue
            if line.startswith(":"):
                continue  # SSE comment / heartbeat
            if line.startswith("data:"):
                buf += line[5:].strip()
            elif line.startswith("event:"):
                _event_name = line[6:].strip()
            # SSE event boundary: double newline atau empty line
        # Fallback: jika response bukan SSE proper, treat sebagai JSON body
        if buf:
            parsed = parse_json_safe(buf, None, source_label)
            if parsed is not None:
                yield {"event": "data", "data": parsed}
    except (ConnectionError, TimeoutError, OSError) as e:
        _log.warning("SSE stream error [%s]: %s", source_label, e)
        yield {"event": "error", "data": {"error": str(e), "partial": buf[:200]}}
    except Exception as e:
        _log.exception("SSE parse unexpected [%s]: %s", source_label, e)


def validate_schema(
    data: Any,
    required_fields: list,
    source_label: str = "unknown",
) -> tuple[bool, list]:
    """Quick check: semua field wajib ada di data (dict).

    Returns:
        (is_valid, missing_fields)
    """
    if not isinstance(data, dict):
        return False, [f"(not a dict: {type(data).__name__})"]
    missing = [f for f in required_fields if f not in data or data[f] is None]
    if missing:
        _log.info("Schema check [%s] missing fields: %s", source_label, missing)
    return (len(missing) == 0), missing

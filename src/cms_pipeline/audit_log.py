import json
from datetime import datetime, timezone
from pathlib import Path

LOG_FILE = Path("audit_log.jsonl")


def log_event(event: dict) -> None:
    """Append one JSON line per action. Never pass credentials in here."""
    record = {"timestamp": datetime.now(timezone.utc).isoformat(), **event}
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
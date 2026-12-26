import argparse
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.usage import usage_recorder


def load_events(path: Path, since_days: int | None) -> list[dict[str, Any]]:
    cutoff = (
        datetime.now(timezone.utc) - timedelta(days=since_days)
        if since_days is not None
        else None
    )
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(line)
            timestamp = datetime.fromisoformat(event["timestamp"])
            if cutoff is None or timestamp >= cutoff:
                events.append(event)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            continue
    return events


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Resume las métricas anónimas del servidor MCP.",
    )
    parser.add_argument(
        "--since-days",
        type=int,
        help="Limitar el resumen a los últimos N días.",
    )
    args = parser.parse_args()

    path = usage_recorder.path
    if not path.exists():
        print(f"No hay métricas todavía: {path}")
        return

    events = load_events(path, args.since_days)
    initializations = [event for event in events if event.get("event") == "initialize"]
    calls = [event for event in events if event.get("event") == "tools/call"]

    print(f"Archivo: {path}")
    print(f"Peticiones registradas: {len(events)}")
    print(f"Inicializaciones de clientes: {len(initializations)}")
    print(f"Llamadas a herramientas: {len(calls)}")
    print("Herramientas:")
    for name, count in Counter(event.get("tool", "unknown") for event in calls).most_common():
        print(f"  {name}: {count}")
    print("Clientes declarados:")
    for name, count in Counter(
        event.get("client_name", "unknown") for event in initializations
    ).most_common():
        print(f"  {name}: {count}")
    print("Estados HTTP:")
    for status, count in Counter(event.get("status", "unknown") for event in events).most_common():
        print(f"  {status}: {count}")


if __name__ == "__main__":
    main()

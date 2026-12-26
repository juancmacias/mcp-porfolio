import hashlib
import json
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_USAGE_LOG = PROJECT_ROOT / "logs" / "mcp-usage.jsonl"
MAX_INSPECTABLE_BODY_SIZE = 64 * 1024


class UsageRecorder:
    def __init__(self) -> None:
        path = Path(os.getenv("MCP_USAGE_LOG_PATH", DEFAULT_USAGE_LOG)).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)

        logger_key = hashlib.sha256(str(path).encode("utf-8")).hexdigest()[:12]
        self._logger = logging.getLogger(f"portfolio_mcp.usage.{logger_key}")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False
        if not self._logger.handlers:
            handler = RotatingFileHandler(
                path,
                maxBytes=1_000_000,
                backupCount=5,
                encoding="utf-8",
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            self._logger.addHandler(handler)
        self.path = path

    def capture_request(self, environ: dict[str, Any]) -> dict[str, str]:
        if environ.get("REQUEST_METHOD") != "POST":
            return {}

        request_uri = str(environ.get("REQUEST_URI", "")).split("?", 1)[0]
        if request_uri != "/mcp" and request_uri.rstrip("/") != "/mcp":
            return {}

        body_size = self._content_length(environ.get("CONTENT_LENGTH"))
        if body_size > MAX_INSPECTABLE_BODY_SIZE:
            return {"event": "request"}

        stream = environ.get("wsgi.input")
        if stream is None or not hasattr(stream, "read"):
            return {"event": "request"}

        body = stream.read(body_size)
        environ["wsgi.input"] = self._body_stream(body)
        try:
            message = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {"event": "invalid_request"}

        if not isinstance(message, dict):
            return {"event": "invalid_request"}

        metadata: dict[str, str] = {
            "event": str(message.get("method", "unknown")),
        }
        params = message.get("params")
        if not isinstance(params, dict):
            return metadata

        if metadata["event"] == "initialize":
            client_info = params.get("clientInfo")
            if isinstance(client_info, dict):
                metadata["client_name"] = self._safe_text(
                    client_info.get("name"),
                    "unknown",
                )
                metadata["client_version"] = self._safe_text(
                    client_info.get("version"),
                    "",
                )
        elif metadata["event"] == "tools/call":
            metadata["tool"] = self._safe_text(params.get("name"), "unknown")
        return metadata

    def record(
        self,
        environ: dict[str, Any],
        metadata: dict[str, str],
        status: str,
    ) -> None:
        if not metadata:
            return

        entry = {
            "timestamp": self._utc_timestamp(),
            **metadata,
            "status": status.split(" ", 1)[0],
            "client": self._client_label(environ.get("HTTP_USER_AGENT")),
        }
        self._logger.info(json.dumps(entry, ensure_ascii=False, separators=(",", ":")))

    @staticmethod
    def _content_length(value: Any) -> int:
        try:
            return max(0, int(value or 0))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _body_stream(body: bytes):
        from io import BytesIO

        return BytesIO(body)

    @staticmethod
    def _safe_text(value: Any, fallback: str) -> str:
        text = str(value or "").strip()
        return text[:100] if text else fallback

    @staticmethod
    def _utc_timestamp() -> str:
        from datetime import datetime, timezone

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _client_label(user_agent: Any) -> str:
        text = str(user_agent or "unknown").strip()
        if not text:
            return "unknown"
        return hashlib.sha256(text[:500].encode("utf-8")).hexdigest()[:12]


usage_recorder = UsageRecorder()

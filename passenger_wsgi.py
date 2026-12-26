import asyncio
import atexit
import json
import os
import sys
import threading

from app.usage import usage_recorder

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

_startup_error = None
_wsgi_app = None
app = None
_lifespan_lock = threading.Lock()
_lifespan_task = None
_lifespan_stop = None
_lifespan_pid = None


def _load_app():
    global _startup_error, _wsgi_app, app

    if _wsgi_app is not None:
        return

    try:
        from a2wsgi import ASGIMiddleware
        from app.main import app as loaded_app

        app = loaded_app
        _wsgi_app = ASGIMiddleware(app)
        _startup_error = None
    except Exception:
        import traceback

        traceback.print_exc()
        _startup_error = {
            "message": "No se pudo iniciar la aplicación MCP.",
        }


_load_app()


async def _run_lifespan(started):
    global _lifespan_stop

    if app is None:
        started.set()
        return

    try:
        async with app.router.lifespan_context(app):
            _lifespan_stop = asyncio.Event()
            started.set()
            await _lifespan_stop.wait()
    finally:
        started.set()


def _start_lifespan():
    global _lifespan_task, _lifespan_pid

    pid = os.getpid()
    if _lifespan_pid == pid:
        return

    with _lifespan_lock:
        if _lifespan_pid == pid:
            return

        started = threading.Event()
        _lifespan_task = asyncio.run_coroutine_threadsafe(
            _run_lifespan(started),
            _wsgi_app.loop,
        )
        if not started.wait(timeout=15):
            raise RuntimeError("Timeout al iniciar el ciclo de vida ASGI")
        if _lifespan_task.done():
            _lifespan_task.result()
        _lifespan_pid = pid


def _stop_lifespan():
    if (
        _lifespan_task is None
        or _lifespan_stop is None
        or _wsgi_app is None
    ):
        return

    _wsgi_app.loop.call_soon_threadsafe(_lifespan_stop.set)
    _lifespan_task.result(timeout=15)


atexit.register(_stop_lifespan)


def application(environ, start_response):
    _load_app()
    if _startup_error is not None:
        body = json.dumps(
            {
                "status": "startup_error",
                "service": "portfolio-mcp",
                **_startup_error,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        start_response(
            "500 Internal Server Error",
            [
                ("Content-Type", "application/json; charset=utf-8"),
                ("Content-Length", str(len(body))),
                ("Cache-Control", "no-store"),
            ],
        )
        return [body]

    metadata = usage_recorder.capture_request(environ)

    def track_status(status, headers, exc_info=None):
        usage_recorder.record(environ, metadata, status)
        return start_response(status, headers, exc_info)

    _start_lifespan()
    return _wsgi_app(environ, track_status)

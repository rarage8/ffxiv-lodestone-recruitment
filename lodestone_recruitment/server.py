from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from . import config
from .service import RefreshCancelled, RecruitmentService

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
LOGGER = logging.getLogger(__name__)

SERVICE = RecruitmentService()
REFRESH_LOCK = threading.Lock()
REFRESH_STATE = {
    "running": False,
    "phase": "idle",
    "cancel_requested": False,
    "processed": 0,
    "total": 0,
    "matched": 0,
    "current_title": "",
    "last_started_at": None,
    "last_finished_at": None,
    "last_error": None,
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _refresh_status_payload() -> dict:
    return dict(REFRESH_STATE)


def _update_refresh_state(**kwargs) -> None:
    REFRESH_STATE.update(kwargs)


def _run_refresh_job() -> None:
    try:
        payload = SERVICE.refresh(
            progress_callback=_update_refresh_state,
            should_cancel=lambda: bool(REFRESH_STATE.get("cancel_requested")),
        )
        _update_refresh_state(
            running=False,
            phase="completed",
            cancel_requested=False,
            processed=REFRESH_STATE.get("total", 0),
            matched=payload.get("count", 0),
            current_title="",
            last_finished_at=_utc_now(),
            last_error=None,
        )
    except RefreshCancelled as exc:
        _update_refresh_state(
            running=False,
            phase="cancelled",
            cancel_requested=False,
            current_title="",
            last_finished_at=_utc_now(),
            last_error=str(exc),
        )
    except Exception as exc:
        LOGGER.exception("Refresh job failed")
        _update_refresh_state(
            running=False,
            phase="failed",
            cancel_requested=False,
            current_title="",
            last_finished_at=_utc_now(),
            last_error=str(exc),
        )


class RecruitmentHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(config.WEB_DIR), **kwargs)

    def guess_type(self, path: str) -> str:
        content_type = super().guess_type(path)
        if content_type.startswith("text/") or content_type in {"application/javascript", "application/json"}:
            return f"{content_type}; charset=utf-8"
        return content_type

    def _send_json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/api/recruitments"):
            self._send_json(SERVICE.load_saved())
            return
        if self.path.startswith("/api/refresh-status"):
            self._send_json(_refresh_status_payload())
            return
        if self.path.startswith("/api/status"):
            self._send_json(
                {
                    "extractor_mode": SERVICE.extractor.mode,
                    "listing_tags": config.LISTING_TAGS,
                    "listing_pages": config.LISTING_PAGES,
                    "max_candidates": config.MAX_CANDIDATES,
                }
            )
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        if self.path.startswith("/api/refresh-cancel"):
            with REFRESH_LOCK:
                if not REFRESH_STATE.get("running"):
                    _update_refresh_state(cancel_requested=False)
                    self._send_json(_refresh_status_payload(), status=200)
                    return
                _update_refresh_state(cancel_requested=True, phase="cancelling")
                self._send_json(_refresh_status_payload(), status=202)
                return

        if not self.path.startswith("/api/refresh"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        with REFRESH_LOCK:
            if REFRESH_STATE.get("running"):
                self._send_json(_refresh_status_payload(), status=202)
                return

            _update_refresh_state(
                running=True,
                phase="queued",
                cancel_requested=False,
                processed=0,
                total=0,
                matched=0,
                current_title="",
                last_started_at=_utc_now(),
                last_finished_at=None,
                last_error=None,
            )
            thread = threading.Thread(target=_run_refresh_job, daemon=True)
            thread.start()
            self._send_json(_refresh_status_payload(), status=202)


def run_server() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", config.DEFAULT_PORT), RecruitmentHandler)
    LOGGER.info("Serving recruitment board on http://127.0.0.1:%s", config.DEFAULT_PORT)
    server.serve_forever()

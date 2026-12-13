"""Backend API (FastAPI) and the dashboard files. Listens on this computer only; sentences are not logged or stored."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware
from typing import Literal

from . import __version__, evaluation
from .bridge import ERROR
from .core import ROOT, ReplayLibrary, RulesEngine, msg

STATIC = ROOT / "dashboard" / "static"
CSP = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
BAD = msg("bad_request", "The request was not valid.", "கோரிக்கை சரியாக இல்லை.")
BROKEN = msg("server_error", "The backend had an error. Please try again.", "Backend-இல் பிழை ஏற்பட்டது. மீண்டும் முயலவும்.")
MISSING = msg("not_found", "This entry does not exist.", "இந்தப் பதிவு இல்லை.")


class CheckIn(BaseModel):
    text: str = Field(max_length=5000)                                # the pipeline has its own limit and message (300 characters)
    mode: Literal["rules_only", "full_ai"]


def create_app(rules: RulesEngine | None = None, replay: ReplayLibrary | None = None, bridge=None) -> FastAPI:
    app = FastAPI(title="MOZHI", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
    rules, replay = rules or RulesEngine(), replay or ReplayLibrary()
    # no CORS headers, and only local host names: another web page cannot use this backend
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    @app.middleware("http")
    async def headers(request: Request, call_next):
        try:
            r = await call_next(request)
        except Exception as e:  # noqa: BLE001
            print(f"error in {request.url.path}: {type(e).__name__}")
            r = JSONResponse({"error": BROKEN}, 500)
        r.headers.update({"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})
        return r

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"error": BAD}, 422)                      # without the input, which the default message would repeat

    def ai_state() -> dict:
        return bridge.worker() if bridge else {"state": "not_connected"}

    @app.get("/api/health")
    def health():
        return {"app_version": __version__, "rules_only": True, "full_ai": ai_state(), "replay": len(replay.items)}

    @app.post("/api/check")
    def check(q: CheckIn):
        """The rule result at once; in full mode also a job for the Kaggle worker."""
        out = {"rules": rules.check(q.text), "job": None, "ai_error": None}
        if q.mode == "full_ai" and out["rules"]["response"]["status"] != "failed":
            if bridge is None:
                out["ai_error"] = ERROR["not_connected"]
            else:
                j = bridge.submit(q.text)
                out["ai_error" if "error" in j and "id" not in j else "job"] = j["error"] if "id" not in j else j
        return out

    @app.get("/api/jobs/{job_id}")
    def job(job_id: str):
        j = bridge.get(job_id) if bridge else None
        return j or JSONResponse({"error": MISSING}, 404)

    @app.get("/api/replay")
    def replay_list():
        return replay.list()

    @app.get("/api/replay/{example_id}")
    def replay_one(example_id: str):
        return replay.get(example_id) or JSONResponse({"error": MISSING}, 404)

    @app.get("/api/evaluation")
    def evaluation_data():
        return evaluation.load()

    @app.get("/api/figures/{name}")
    def figure(name: str):
        p = evaluation.figure(name)
        return FileResponse(p) if p else JSONResponse({"error": MISSING}, 404)

    if STATIC.is_dir():
        app.mount("/", StaticFiles(directory=STATIC, html=True), name="dashboard")
    return app

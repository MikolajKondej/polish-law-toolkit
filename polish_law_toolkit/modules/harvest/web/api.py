"""The state of the bulk fetching over HTTP: whether it is held, the queue in numbers, and its entries.

Served under `/api/pobieranie/...` once the API module mounts it (`service.py`).  Read
only: pausing, resuming and starting stay on the page's own buttons, which are
guarded against a request from outside this machine (`local_only`), and a service
that would have to repeat that guard is better left out.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from polish_law_toolkit.modules.harvest import control
from polish_law_toolkit.web.deps import Deps

STATES = ("czeka", "wstrzymany")


def router(deps: Deps) -> APIRouter:
    router = APIRouter()
    get_db = deps.get_db

    @router.get("")
    def api_status():
        """Stan pobierania masowego: wstrzymanie, przerwa po odmowie źródła i liczby kolejki."""
        now = control.utcnow()
        with get_db() as db:
            until = control.brake_until(db, now)
            return {"wstrzymane": control.is_paused(db),
                    "przerwa_do": control.iso(until) if until else None,
                    "kolejka": db.queue_counts(control.iso(now)),
                    "wyniki": db.queue_outcome_counts(),
                    "katalog": {"akty": db.catalog_size(), "fale": db.catalog_wave_counts()}}

    @router.get("/kolejka")
    def api_queue(stan: str | None = None, limit: int = 50):
        """Wpisy kolejki wedle kolejności pobierania (`stan`: czeka, wstrzymany)."""
        if stan is not None and stan not in STATES:
            raise HTTPException(422, f"stan: jeden z {', '.join(STATES)}.")
        with get_db() as db:
            rows = db.queue_page(state=stan, limit=max(1, min(limit, 500)))
        return {"wpisy": [dict(r) for r in rows]}

    @router.get("/bledy")
    def api_errors(limit: int = 20):
        """Ostatnie błędy, które kolejka jeszcze pamięta."""
        with get_db() as db:
            rows = db.queue_errors(max(1, min(limit, 200)))
        return {"bledy": [dict(r) for r in rows]}

    return router

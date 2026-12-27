"""The state of the program over HTTP: its modules and the latest tasks.

Served under `/api/system/...`.  The one service this module offers itself: what the
program is made of and what it has been doing is what a program that reads its data
needs first, to know which of the other services are there and how current the data is.
Read only.
"""

from __future__ import annotations

from fastapi import APIRouter

from polish_law_toolkit.modules import state
from polish_law_toolkit.web.deps import Deps


def router(deps: Deps) -> APIRouter:
    router = APIRouter()
    get_db = deps.get_db

    @router.get("/moduly")
    def api_modules():
        """Moduły obecne w programie i stan każdego (aktywny, wyłączony, do instalacji…)."""
        with get_db() as db:
            states = state.read(db)
        return {"moduly": [{"nazwa": s.name, "etykieta": s.module.label if s.module else None,
                            "opis": s.module.description if s.module else None,
                            "stan": s.state, "zainstalowana": s.installed, "oczekiwana": s.expected,
                            "wymaga": list(s.module.requires) if s.module else []}
                           for s in states.values()]}

    @router.get("/zadania")
    def api_tasks(limit: int = 20):
        """Ostatnie zadania (przebiegi), od najnowszego, ze stanem i czasem."""
        with get_db() as db:
            runs = db.recent_runs(max(1, min(limit, 100)))
        keep = ("id", "requested", "eli", "job", "kind", "status", "started_at", "finished_at")
        return {"zadania": [{k: dict(r).get(k) for k in keep} for r in runs]}

    return router

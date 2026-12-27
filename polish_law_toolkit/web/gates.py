"""The two gates every write passes before any route runs.

Kept apart from `create_app` because they are about who may write, not about
what the pages look like, and because a reader auditing the access rules should
find them in one short file.  Both are plain middleware: the one added last runs
first, so `install` keeps the order `create_app` always had.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse

from . import machinery, person


def install(app: FastAPI, *, bound_to_loopback: bool) -> None:
    @app.middleware("http")
    async def refuse_cross_site_writes(request: Request, call_next):
        """Refuse a form posted from another site to this one.

        Every write here is a plain form POST, and the server listens on a
        well-known local port: any page open in the same browser could post
        `.../usun-dane` or `.../zatrzymaj` to it.  The browser says where the
        request came from (`Origin`, or `Sec-Fetch-Site`), so a write whose
        origin is not this very host is refused.  A request with neither header
        (a script, the test client, `curl`) is not a browser being steered by a
        page and passes as before.
        """
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            fetch_site = request.headers.get("sec-fetch-site")
            foreign = fetch_site == "cross-site"
            if origin and origin != "null":
                foreign = foreign or urlsplit(origin).netloc != request.headers.get("host", "")
            elif origin == "null":
                foreign = True
            if foreign:
                return PlainTextResponse(
                    "Odmowa: żądanie zapisu przyszło z innej strony niż ta aplikacja.",
                    status_code=403)
        return await call_next(request)

    @app.middleware("http")
    async def shut_machinery_to_strangers(request: Request, call_next):
        """Where nobody is signed in and the server is open to the network, nobody here is a
        person with a role, so the machinery stays shut (as `Deps.can_change` says).

        `/ustawienia` itself holds the address of a service the program sends a secret to: a
        stranger who could point it elsewhere would be handed the secret.  A module that brings
        login (`Module.request_gates`) stands outside this and has already said, by
        `person.LOGIN_ON` or `request.state.gated`, that the person is dealt with by its rules.
        A request from inside this process (the exporter's test client) is not a stranger.
        """
        in_process = bool(request.client and request.client.host == "testclient")
        if (not in_process and not bound_to_loopback and not person.LOGIN_ON.get()
                and not getattr(request.state, "gated", False)
                and machinery.is_machinery(request.method, request.url.path)):
            return PlainTextResponse("Bez logowania zmiany ustawień i uruchamianie pobierania są możliwe "
                                     "tylko na komputerze z serwerem.", status_code=403)
        return await call_next(request)

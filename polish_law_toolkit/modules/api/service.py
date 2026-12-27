"""`api.services`: the state of the program itself, offered by the API module to itself."""

from __future__ import annotations


def services():
    from polish_law_toolkit.modules.api.hooks import Service

    return [Service(
        name="system", label="Stan programu",
        description="Moduły i ich stan oraz ostatnie zadania.",
        router="polish_law_toolkit.modules.api.web.system")]

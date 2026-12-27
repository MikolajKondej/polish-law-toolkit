"""`api.services`: the state of the bulk-fetching queue, offered to the API module."""

from __future__ import annotations


def services():
    from polish_law_toolkit.modules.api.hooks import Service

    return [Service(
        name="pobieranie", label="Pobieranie masowe",
        description="Stan kolejki pobierania masowego: wstrzymanie, przerwa, liczby i wpisy kolejki.",
        router="polish_law_toolkit.modules.harvest.web.api")]

"""Every module present offers its services to the API module, and the catalog lists them."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from polish_law_toolkit import modules
from polish_law_toolkit.config import Settings
from polish_law_toolkit.web.app import create_app


@pytest.fixture
def client(tmp_path):
    settings = Settings(root=tmp_path)
    settings.ensure_dirs()
    return TestClient(create_app(settings))


def test_every_module_that_offers_a_service_has_it_in_the_catalog_and_none_is_refused(client):
    catalog = client.get("/api").json()
    listed = {s["modul"] for s in catalog["uslugi"] if s["modul"]}
    offering = {m.name for m in modules.active()
                if any(point == "api.services" for point, _spec in m.contributes)}
    assert offering and offering <= listed
    assert "pominiete" not in catalog


def test_every_module_that_offers_a_service_declares_that_it_enhances_the_api_module():
    for module in modules.present():
        if any(point == "api.services" for point, _spec in module.contributes) and module.name != "api":
            assert "api" in module.enhances, module.name


def test_the_api_module_offers_the_modules_and_the_latest_tasks(client):
    listed = client.get("/api/system/moduly").json()["moduly"]
    names = {m["nazwa"]: m for m in listed}
    assert names["api"]["stan"] == "aktywny" and "unified" in names["eksport"]["wymaga"]
    assert client.get("/api/system/zadania").json() == {"zadania": []}

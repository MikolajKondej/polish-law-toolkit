"""The state of the bulk fetching over `/api/pobieranie`."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from polish_law_toolkit.config import Settings
from polish_law_toolkit.db import Database
from polish_law_toolkit.web.app import create_app


@pytest.fixture
def settings(tmp_path):
    made = Settings(root=tmp_path)
    made.ensure_dirs()
    return made


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))


def test_the_status_says_whether_the_queue_is_held_and_counts_it(settings, client):
    body = client.get("/api/pobieranie").json()
    assert body["wstrzymane"] is False and body["przerwa_do"] is None
    assert body["kolejka"]["total"] == 0 and body["katalog"]["akty"] == 0
    with Database(settings.database_url) as db:
        db.harvest_set("paused", "1")
        db.enqueue("DU/2020/1", "unified", "pobierz", 5)
        db.conn.commit()
    body = client.get("/api/pobieranie").json()
    assert body["kolejka"]["total"] == 1
    assert [r["eli"] for r in client.get("/api/pobieranie/kolejka").json()["wpisy"]] == ["DU/2020/1"]


def test_a_state_of_the_queue_that_does_not_exist_is_refused(client):
    assert client.get("/api/pobieranie/kolejka?stan=nie-ma").status_code == 422
    assert client.get("/api/pobieranie/bledy").json() == {"bledy": []}

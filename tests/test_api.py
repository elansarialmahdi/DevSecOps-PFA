from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app, get_store


class FakeNoteStore:
    def __init__(self) -> None:
        self.notes: list[dict[str, Any]] = []
        self.next_id = 1

    def check(self) -> None:
        return None

    def list_notes(self) -> list[dict[str, Any]]:
        return self.notes

    def create_note(self, content: str) -> dict[str, Any]:
        note = {
            "id": self.next_id,
            "content": content,
            "created_at": datetime.now(UTC),
        }
        self.next_id += 1
        self.notes.append(note)
        return note


@pytest.fixture
def client() -> Any:
    store = FakeNoteStore()
    app.dependency_overrides[get_store] = lambda: store
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def test_homepage_is_served(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "DevSecOps Notes" in response.text


def test_health_check_uses_store(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_note_can_be_created_and_listed(client: TestClient) -> None:
    created = client.post("/api/notes", json={"content": "First note"})
    listed = client.get("/api/notes")

    assert created.status_code == 201
    assert created.json()["content"] == "First note"
    assert listed.status_code == 200
    assert [note["content"] for note in listed.json()] == ["First note"]


def test_note_content_is_validated_before_storage(client: TestClient) -> None:
    response = client.post("/api/notes", json={"content": "x" * 201})

    assert response.status_code == 422

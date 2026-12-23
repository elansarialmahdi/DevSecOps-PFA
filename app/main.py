"""FastAPI app with a static page and a PostgreSQL-backed notes API."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Protocol

import psycopg
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.database import PostgresNoteStore
from app.vulnerable_demo import router as vulnerable_router

STATIC_PAGE = Path(__file__).parent / "static" / "index.html"


class NoteStore(Protocol):
    def check(self) -> None: ...

    def list_notes(self) -> list[dict[str, Any]]: ...

    def create_note(self, content: str) -> dict[str, Any]: ...


class NoteCreate(BaseModel):
    content: Annotated[str, Field(min_length=1, max_length=200)]


class Note(NoteCreate):
    id: int
    created_at: datetime


def get_store() -> NoteStore:
    return PostgresNoteStore()


app = FastAPI(title="Notes API", version="0.1.0")
app.include_router(vulnerable_router)


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_PAGE)


@app.get("/api/health")
def health(store: Annotated[NoteStore, Depends(get_store)]) -> dict[str, str]:
    try:
        store.check()
    except psycopg.Error as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from error
    return {"status": "ok"}


@app.get("/api/notes", response_model=list[Note])
def list_notes(store: Annotated[NoteStore, Depends(get_store)]) -> list[dict[str, Any]]:
    return store.list_notes()


@app.post("/api/notes", response_model=Note, status_code=status.HTTP_201_CREATED)
def create_note(
    note: NoteCreate, store: Annotated[NoteStore, Depends(get_store)]
) -> dict[str, Any]:
    return store.create_note(note.content)

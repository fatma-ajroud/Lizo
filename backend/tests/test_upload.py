from collections.abc import Iterator
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, delete, event, func, select
from sqlalchemy.orm import Session
from starlette.types import Message, Receive, Scope, Send

from app.config import Settings
from app.extraction.intake import MAX_BYTES, MAX_PAGES
from app.invoices.models import Invoice
from app.main import create_app
from tests.make_pdf import make_invoice_pdf

PDF = make_invoice_pdf()


@pytest.fixture
def client(engine: Engine, test_database_url: str, tmp_path: Path) -> Iterator[TestClient]:
    """The whole app, with the test database and a temporary folder for the files."""
    settings = Settings(database_url=SecretStr(test_database_url), storage_dir=tmp_path)
    with TestClient(create_app(settings), raise_server_exceptions=False) as test_client:
        yield test_client
    with Session(engine) as session, session.begin():  # uploads are really saved
        session.execute(delete(Invoice))


def upload(client: TestClient, data: bytes, name: str = "invoice.pdf") -> httpx2.Response:
    return client.post("/api/invoices", files={"file": (name, data, "application/pdf")})


def count_invoices(engine: Engine) -> int | None:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(Invoice))


def test_a_valid_pdf_is_accepted(client: TestClient, engine: Engine, tmp_path: Path) -> None:
    response = upload(client, PDF)

    assert response.status_code == 201
    invoice_id = response.json()["id"]
    assert response.json() == {"id": invoice_id, "status": "processing"}
    assert count_invoices(engine) == 1
    assert (tmp_path / f"invoices/{invoice_id}/original.pdf").read_bytes() == PDF


def test_the_same_file_again_gives_the_first_invoice(client: TestClient, engine: Engine) -> None:
    first = upload(client, PDF)
    second = upload(client, PDF, name="copy.pdf")

    assert second.status_code == 200
    assert second.json() == first.json()
    assert count_invoices(engine) == 1


@pytest.mark.parametrize(
    ("data", "status", "code"),
    [
        (b"Just some text", 415, "not_a_pdf"),
        (b"", 415, "not_a_pdf"),
        (make_invoice_pdf(password="secret"), 422, "locked"),
        (PDF[: len(PDF) // 2], 422, "damaged"),
        (make_invoice_pdf(pages=MAX_PAGES + 1), 422, "too_many_pages"),
        (PDF + b"\0" * (MAX_BYTES + 1 - len(PDF)), 413, "too_large"),
    ],
    ids=["text", "empty", "password", "cut in half", "too many pages", "one byte too large"],
)
def test_a_refused_file_says_why(
    client: TestClient, engine: Engine, data: bytes, status: int, code: str
) -> None:
    response = upload(client, data)

    assert response.status_code == status
    assert response.json()["code"] == code
    assert response.json()["message"]
    assert count_invoices(engine) == 0


def test_the_largest_file_is_accepted(client: TestClient) -> None:
    assert upload(client, PDF + b"\0" * (MAX_BYTES - len(PDF))).status_code == 201


def test_a_huge_upload_of_unknown_size_is_refused(client: TestClient) -> None:
    def body() -> Iterator[bytes]:
        """Send too much, without saying the size first."""
        yield b'--x\r\nContent-Disposition: form-data; name="file"; filename="a.pdf"\r\n\r\n'
        for _ in range(21):
            yield b"\0" * 1024**2

    headers = {"Content-Type": "multipart/form-data; boundary=x"}
    response = client.post("/api/invoices", content=body(), headers=headers)

    assert response.status_code == 413


def test_a_huge_announced_size_is_refused(client: TestClient) -> None:
    assert upload(client, b"\0" * (MAX_BYTES * 2)).status_code == 413


def test_a_request_without_a_file(client: TestClient) -> None:
    assert client.post("/api/invoices").status_code == 422


def test_success_is_only_answered_once_saved(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = client.app
    statuses = []

    async def watched_app(scope: Scope, receive: Receive, send: Send) -> None:
        async def watched_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                statuses.append(message["status"])
            await send(message)

        await app(scope, receive, watched_send)

    def fail(session: Session) -> None:
        if not session.in_nested_transaction():  # only the final save fails
            raise ConnectionError("the database went away")

    # The test client hides an answer that was followed by an error, so look at what is sent.
    monkeypatch.setattr(client._transport, "app", watched_app)
    event.listen(Session, "before_commit", fail)
    try:
        upload(client, PDF)
    finally:
        event.remove(Session, "before_commit", fail)

    assert statuses == [500]

import hashlib
from collections.abc import Iterator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from evaluation.dataset import Case, fetch, load_cases

TUNE = load_cases("tune")
REPORT = load_cases("report")


def test_no_invoice_or_seller_is_in_both_halves() -> None:
    assert {case.group for case in TUNE}.isdisjoint(case.group for case in REPORT)
    assert {case.expected.seller for case in TUNE}.isdisjoint(
        case.expected.seller for case in REPORT
    )


def test_every_invoice_is_listed_once() -> None:
    ids = [case.id for case in TUNE + REPORT]
    assert len(ids) == len(set(ids)) == 120


@pytest.mark.parametrize("cases", [TUNE, REPORT], ids=["tune", "report"])
def test_each_half_has_every_language_and_condition(cases: list[Case]) -> None:
    kinds = {(case.language, case.condition) for case in cases}
    assert kinds == {(lang, cond) for lang in ("en", "fr") for cond in ("clean", "scan", "photo")}


def test_links_point_to_a_version_that_cannot_change() -> None:
    assert not [case.id for case in TUNE + REPORT if "/resolve/main/" in case.url]


@pytest.fixture
def served_case(tmp_path: Path) -> Iterator[Case]:
    """A one-file website on this computer, so the test needs no internet."""
    site = tmp_path / "site"
    site.mkdir()
    (site / "invoice.pdf").write_bytes(b"an invoice")

    handler = partial(SimpleHTTPRequestHandler, directory=site)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        yield TUNE[0].model_copy(
            update={
                "url": f"http://127.0.0.1:{server.server_port}/invoice.pdf",
                "sha256": hashlib.sha256(b"an invoice").hexdigest(),
            }
        )
        server.shutdown()


def test_fetch_downloads_the_file(served_case: Case, tmp_path: Path) -> None:
    path = fetch(served_case, tmp_path / "cache")
    assert path.read_bytes() == b"an invoice"
    assert path.name == f"{served_case.id}.pdf"


def test_fetch_refuses_a_file_that_changed(
    served_case: Case, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("time.sleep", lambda _: None)  # don't wait between the attempts
    expected_another_file = served_case.model_copy(update={"sha256": "0" * 64})
    with pytest.raises(ValueError, match="hash"):
        fetch(expected_another_file, tmp_path / "cache")
    assert not list((tmp_path / "cache").iterdir())

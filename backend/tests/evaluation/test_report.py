from pathlib import Path

import pytest

from evaluation import __main__ as command
from evaluation.dataset import Case
from evaluation.report import as_markdown


def test_empty_pipeline_finds_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_download(case: Case, cache_dir: Path) -> Path:
        return cache_dir / case.id

    monkeypatch.setattr(command, "fetch", no_download)
    report = command.evaluate("empty", "tune")

    assert report.overall.invoices == 64
    assert report.overall.correct == report.overall.wrong == 0
    assert report.overall.missing == 442
    assert report.overall.correctly_empty == 6  # not answering is right for these

    table = as_markdown(report)
    assert "| **All** | 64 | 1.3% | 0 | 442 | none verified |" in table
    assert "| fr | " in table

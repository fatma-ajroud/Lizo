"""Measure accuracy: uv run python -m evaluation --split tune --pipeline empty"""

import argparse
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import get_args

from app.extraction.pdf_text import read_words
from app.extraction.rules import suggest_by_rules
from app.extraction.types import Confidence, FieldName
from evaluation.dataset import Split, fetch, load_cases
from evaluation.download import CACHE_DIR
from evaluation.report import as_markdown
from evaluation.score import NO_ANSWER, Answer, Report, Result, score_case, summarize

Pipeline = Callable[[Path], Mapping[FieldName, Answer]]

RESULTS_DIR = Path("data/results")


def read_by_rules(path: Path) -> Mapping[FieldName, Answer]:
    """Only PDFs for now: Lizo cannot read pictures yet."""
    if path.suffix != ".pdf":
        return {}
    return {
        suggestion.field: Answer(suggestion.value, Confidence.CHECK)
        for suggestion in suggest_by_rules(read_words(path.read_bytes()))
    }


PIPELINES: dict[str, Pipeline] = {
    # Answers nothing. It proves that the scorer runs, and every real pipeline must beat it.
    "empty": lambda path: {},
    "rules": read_by_rules,
}


def evaluate(pipeline: str, split: Split) -> Report:
    results = []
    for case in load_cases(split):
        answers = PIPELINES[pipeline](fetch(case, CACHE_DIR))
        for field, outcome in score_case(case.expected, answers).items():
            confidence = answers.get(field, NO_ANSWER).confidence
            results.append(
                Result(case.id, case.language, case.condition, field, outcome, confidence)
            )
    return summarize(results)


def main() -> None:
    parser = argparse.ArgumentParser(prog="evaluation")
    parser.add_argument("--split", choices=get_args(Split), default="tune")
    parser.add_argument("--pipeline", choices=PIPELINES, required=True)
    options = parser.parse_args()

    report = evaluate(options.pipeline, options.split)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{options.pipeline}-{options.split}.json"
    path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    print(as_markdown(report))
    print(f"\nSaved in {path}")


if __name__ == "__main__":
    main()

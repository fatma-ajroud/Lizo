"""Show a report as a Markdown table, ready to paste in a README."""

from evaluation.score import Report, Tally

HEADER = """\
| Group | Invoices | Accuracy | Wrong | Missing | Verified but wrong |
|---|---|---|---|---|---|"""


def as_markdown(report: Report) -> str:
    rows = [_row("**All**", report.overall)]
    for groups in (report.by_field, report.by_language, report.by_condition):
        rows += [_row(name, tally) for name, tally in groups.items()]
    return "\n".join([HEADER, *rows])


def _row(name: str, tally: Tally) -> str:
    rate = tally.verified_wrong_rate
    safety = "none verified" if rate is None else f"{rate:.1%} of {tally.verified}"
    return (
        f"| {name} | {tally.invoices} | {tally.accuracy:.1%} "
        f"| {tally.wrong} | {tally.missing} | {safety} |"
    )

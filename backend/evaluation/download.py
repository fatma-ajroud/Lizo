"""Download the test invoices: uv run python -m evaluation.download"""

from pathlib import Path

import pooch

from evaluation.dataset import fetch, load_cases

CACHE_DIR = Path("data/evaluation")


def main() -> None:
    pooch.get_logger().setLevel("WARNING")  # one line of progress is enough
    cases = load_cases("tune") + load_cases("report")
    for done, case in enumerate(cases, start=1):
        fetch(case, CACHE_DIR)
        print(f"\r{done} of {len(cases)} invoices", end="", flush=True)
    print(f"\nSaved in {CACHE_DIR.resolve()}")


if __name__ == "__main__":
    main()

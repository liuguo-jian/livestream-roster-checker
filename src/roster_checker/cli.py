"""Command-line interface: roster-check <roster.json>."""
from __future__ import annotations

import argparse
import json
import sys

from .checker import Rules, check
from .models import Roster


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="roster-check",
        description="Validate a livestream anchor roster against hard rules.",
    )
    parser.add_argument("roster", help="path to a roster JSON file")
    parser.add_argument(
        "--max-sessions", type=int, default=2,
        help="max sessions per anchor per day (default 2)",
    )
    parser.add_argument(
        "--max-minutes", type=int, default=360,
        help="max on-air minutes per anchor per day (default 360)",
    )
    parser.add_argument(
        "--min-rest", type=int, default=60,
        help="minimum rest minutes between sessions (default 60)",
    )
    parser.add_argument(
        "--max-rest", type=int, default=180,
        help="maximum rest minutes between sessions (default 180)",
    )
    args = parser.parse_args(argv)

    with open(args.roster, encoding="utf-8") as fh:
        roster = Roster.from_dict(json.load(fh))

    rules = Rules(
        max_sessions_per_day=args.max_sessions,
        max_minutes_per_day=args.max_minutes,
        min_rest_minutes=args.min_rest,
        max_rest_minutes=args.max_rest,
    )
    report = check(roster, rules)
    print(report.render())
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())

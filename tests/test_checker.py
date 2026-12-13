import copy
import json
from pathlib import Path

from roster_checker import Roster, Rules, check

EXAMPLE = Path(__file__).parent.parent / "examples" / "roster.example.json"


def load_example() -> Roster:
    return Roster.from_dict(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def rules_of(report) -> set[str]:
    return {v.rule for v in report.violations}


def test_example_roster_passes():
    report = check(load_example())
    assert report.ok, report.render()


def test_third_session_is_rejected():
    roster = load_example()
    # Give anchor-h a third session by stealing C1 from anchor-f.
    roster.slot("C1").anchor = "anchor-h"
    roster.pairs = [p for p in roster.pairs if p != ["C1", "C3"]]
    report = check(roster)
    assert "daily-load" in rules_of(report)


def test_short_rest_is_rejected():
    roster = load_example()
    # Move B2 to start 30 minutes after A1 ends (A1 ends 10:00).
    b2 = roster.slot("B2")
    b2.start, b2.end = "10:30", "13:30"
    report = check(roster)
    assert "rest" in rules_of(report)


def test_dark_room_is_reported_with_window():
    roster = load_example()
    roster.slot("A4").anchor = None
    report = check(roster)
    coverage = [v for v in report.violations if v.rule == "coverage"]
    assert coverage
    assert any("A4" in v.message for v in coverage)


def test_split_pair_is_rejected():
    roster = load_example()
    roster.slot("B6").anchor = "anchor-c"
    report = check(roster)
    assert "pairs" in rules_of(report)


def test_double_booking_is_rejected():
    roster = load_example()
    # anchor-h already has A1 07:00-10:00; add an overlapping slot.
    roster.slot("B1").anchor = "anchor-h"
    roster.pairs = [p for p in roster.pairs if p != ["A3", "B1"]]
    report = check(roster)
    assert "double-booking" in rules_of(report)


def test_gap_allowed_room_may_be_dark():
    roster = load_example()
    roster.slot("C2").anchor = None
    roster.slot("C4").anchor = None
    report = check(roster)
    assert report.ok, report.render()


def test_custom_rules_are_honoured():
    roster = load_example()
    strict = Rules(max_sessions_per_day=1)
    report = check(roster, strict)
    assert "daily-load" in rules_of(report)


def test_every_violation_is_reported_not_just_the_first():
    roster = load_example()
    roster.slot("A4").anchor = None
    roster.slot("B6").anchor = "anchor-c"
    report = check(roster)
    assert {"coverage", "pairs"} <= rules_of(report)

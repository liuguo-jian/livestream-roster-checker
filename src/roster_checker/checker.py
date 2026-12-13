"""Core validation logic.

The checker enforces the hard rules a livestream operations team actually
runs on:

1. An anchor works at most ``max_sessions_per_day`` sessions and at most
   ``max_minutes_per_day`` minutes per day.
2. The rest between an anchor's consecutive sessions stays within
   ``[min_rest_minutes, max_rest_minutes]``.
3. An anchor is never double-booked into overlapping slots.
4. Rooms that disallow gaps are covered continuously from open to close;
   a gap is reported with its exact time window.
5. Fixed slot pairs (e.g. A5+B6) are staffed by the same anchor.

Every rule is checked against the whole roster at once, and every
violation is reported — the checker never stops at the first problem.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .models import Roster, Slot, fmt_minutes


@dataclass
class Rules:
    max_sessions_per_day: int = 2
    max_minutes_per_day: int = 6 * 60
    min_rest_minutes: int = 60
    max_rest_minutes: int = 3 * 60


@dataclass
class Violation:
    rule: str
    message: str

    def __str__(self) -> str:
        return f"[{self.rule}] {self.message}"


@dataclass
class Report:
    violations: list[Violation] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.violations

    def render(self) -> str:
        if self.ok:
            return "OK: roster satisfies every rule."
        lines = [f"FAILED: {len(self.violations)} violation(s)"]
        lines.extend(f"  - {v}" for v in self.violations)
        return "\n".join(lines)


def _slots_by_anchor(roster: Roster) -> dict[str, list[Slot]]:
    by_anchor: dict[str, list[Slot]] = {}
    for slot in roster.slots:
        if slot.anchor:
            by_anchor.setdefault(slot.anchor, []).append(slot)
    for slots in by_anchor.values():
        slots.sort(key=lambda s: s.start_min)
    return by_anchor


def check_daily_load(roster: Roster, rules: Rules, report: Report) -> None:
    for anchor, slots in _slots_by_anchor(roster).items():
        if len(slots) > rules.max_sessions_per_day:
            ids = ", ".join(s.id for s in slots)
            report.violations.append(
                Violation(
                    "daily-load",
                    f"{anchor} works {len(slots)} sessions ({ids}), "
                    f"limit is {rules.max_sessions_per_day}",
                )
            )
        total = sum(s.duration_min for s in slots)
        if total > rules.max_minutes_per_day:
            report.violations.append(
                Violation(
                    "daily-load",
                    f"{anchor} works {total} minutes, "
                    f"limit is {rules.max_minutes_per_day}",
                )
            )


def check_rest(roster: Roster, rules: Rules, report: Report) -> None:
    for anchor, slots in _slots_by_anchor(roster).items():
        for prev, nxt in zip(slots, slots[1:]):
            rest = nxt.start_min - prev.end_min
            if rest < rules.min_rest_minutes:
                report.violations.append(
                    Violation(
                        "rest",
                        f"{anchor} rests only {rest} min between {prev.id} "
                        f"and {nxt.id}, minimum is {rules.min_rest_minutes}",
                    )
                )
            elif rest > rules.max_rest_minutes:
                report.violations.append(
                    Violation(
                        "rest",
                        f"{anchor} rests {rest} min between {prev.id} "
                        f"and {nxt.id}, maximum is {rules.max_rest_minutes}",
                    )
                )


def check_double_booking(roster: Roster, report: Report) -> None:
    for anchor, slots in _slots_by_anchor(roster).items():
        for i, a in enumerate(slots):
            for b in slots[i + 1 :]:
                if a.overlaps(b):
                    report.violations.append(
                        Violation(
                            "double-booking",
                            f"{anchor} is booked into overlapping slots "
                            f"{a.id} and {b.id}",
                        )
                    )


def check_room_coverage(roster: Roster, report: Report) -> None:
    for room in roster.rooms:
        room_slots = sorted(
            (s for s in roster.slots if s.room == room.id),
            key=lambda s: s.start_min,
        )
        # Unstaffed slots in a no-gap room are gaps by definition.
        for slot in room_slots:
            if slot.anchor is None and not room.allow_gaps:
                report.violations.append(
                    Violation(
                        "coverage",
                        f"room {room.id} slot {slot.id} "
                        f"({fmt_minutes(slot.start_min)}-{fmt_minutes(slot.end_min)}) "
                        f"has no anchor",
                    )
                )
        if room.allow_gaps:
            continue
        cursor = room.open_min
        for slot in room_slots:
            if slot.start_min > cursor:
                report.violations.append(
                    Violation(
                        "coverage",
                        f"room {room.id} is dark "
                        f"{fmt_minutes(cursor)}-{fmt_minutes(slot.start_min)}",
                    )
                )
            cursor = max(cursor, slot.end_min)
        if cursor < room.close_min:
            report.violations.append(
                Violation(
                    "coverage",
                    f"room {room.id} is dark "
                    f"{fmt_minutes(cursor)}-{fmt_minutes(room.close_min)}",
                )
            )


def check_pairs(roster: Roster, report: Report) -> None:
    for pair in roster.pairs:
        anchors = set()
        missing = []
        for slot_id in pair:
            slot = roster.slot(slot_id)
            if slot is None:
                missing.append(slot_id)
            elif slot.anchor:
                anchors.add(slot.anchor)
        if missing:
            report.violations.append(
                Violation(
                    "pairs",
                    f"pair {pair} references unknown slot(s): "
                    f"{', '.join(missing)}",
                )
            )
        if len(anchors) > 1:
            report.violations.append(
                Violation(
                    "pairs",
                    f"paired slots {pair} are split across anchors "
                    f"{sorted(anchors)}",
                )
            )


def check(roster: Roster, rules: Rules | None = None) -> Report:
    rules = rules or Rules()
    report = Report()
    check_daily_load(roster, rules, report)
    check_rest(roster, rules, report)
    check_double_booking(roster, report)
    check_room_coverage(roster, report)
    check_pairs(roster, report)
    return report

"""Data models for the roster checker."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta


def _parse_hhmm(value: str) -> int:
    """Parse an 'HH:MM' clock string into minutes since midnight.

    Times at or past midnight (e.g. '01:00' meaning 1am next day) are the
    caller's responsibility: use 24:00+ style values such as '25:00' for
    1am, or let ``Slot`` normalize an end time earlier than its start.
    """
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


@dataclass
class Slot:
    """One broadcast slot in a room, e.g. A1 07:00-10:00."""

    id: str
    room: str
    start: str  # "HH:MM"
    end: str  # "HH:MM"; if earlier than start it is treated as next-day
    anchor: str | None = None

    @property
    def start_min(self) -> int:
        return _parse_hhmm(self.start)

    @property
    def end_min(self) -> int:
        end = _parse_hhmm(self.end)
        if end <= self.start_min:
            end += 24 * 60
        return end

    @property
    def duration_min(self) -> int:
        return self.end_min - self.start_min

    def overlaps(self, other: "Slot") -> bool:
        return self.start_min < other.end_min and other.start_min < self.end_min


@dataclass
class Room:
    """A livestream room with operating hours."""

    id: str
    open: str  # "HH:MM"
    close: str  # "HH:MM"; earlier than open means next-day close
    allow_gaps: bool = False

    @property
    def open_min(self) -> int:
        return _parse_hhmm(self.open)

    @property
    def close_min(self) -> int:
        close = _parse_hhmm(self.close)
        if close <= self.open_min:
            close += 24 * 60
        return close


@dataclass
class Roster:
    """A full day roster: rooms, slots, and fixed slot pairings."""

    rooms: list[Room]
    slots: list[Slot]
    # Pairs of slot ids that must be staffed by the same anchor,
    # e.g. [["A5", "B6"], ["A6", "B4"]].
    pairs: list[list[str]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "Roster":
        rooms = [Room(**r) for r in data.get("rooms", [])]
        slots = [Slot(**s) for s in data.get("slots", [])]
        return cls(rooms=rooms, slots=slots, pairs=data.get("pairs", []))

    def room(self, room_id: str) -> Room | None:
        for room in self.rooms:
            if room.id == room_id:
                return room
        return None

    def slot(self, slot_id: str) -> Slot | None:
        for slot in self.slots:
            if slot.id == slot_id:
                return slot
        return None


def fmt_minutes(minutes: int) -> str:
    """Format minutes-since-midnight back to HH:MM (wrapping past 24h)."""
    minutes %= 24 * 60
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def minutes_to_timedelta(minutes: int) -> timedelta:
    return timedelta(minutes=minutes)


def day_anchor() -> datetime:
    """Midnight today, used only for potential future date-aware checks."""
    now = datetime.now()
    return now.replace(hour=0, minute=0, second=0, microsecond=0)

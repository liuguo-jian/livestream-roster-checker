"""Livestream roster checker: validate anchor schedules against hard rules."""

from .checker import Report, Rules, Violation, check
from .models import Room, Roster, Slot

__version__ = "0.1.0"

__all__ = ["Room", "Roster", "Slot", "Rules", "Violation", "Report", "check"]

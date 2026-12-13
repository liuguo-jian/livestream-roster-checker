# livestream-roster-checker

Validate a livestream anchor roster against the hard rules an operations
team actually runs on — before the schedule goes out, not after someone
notices a room went dark mid-day.

## Why

Multi-room livestream rosters fail in predictable ways: an anchor gets a
third session, two sessions sit back-to-back with no rest, a room has an
unstaffed slot nobody noticed, or a fixed pairing (the anchor who opens
room A in the evening also closes room B at night) gets split between two
people. Eyeballing a spreadsheet catches some of these. This tool checks
all of them, against the whole roster at once, and reports every
violation with the exact slot and time window involved.

## Rules checked

1. **Daily load** — an anchor works at most N sessions and at most M
   minutes per day (defaults: 2 sessions, 360 minutes).
2. **Rest** — the gap between an anchor's consecutive sessions stays
   within a configured window (default: 60–180 minutes).
3. **Double-booking** — an anchor is never in two overlapping slots.
4. **Room coverage** — rooms that disallow gaps are staffed continuously
   from open to close; unstaffed slots and dark windows are reported
   with their times. Rooms may opt into `allow_gaps`.
5. **Fixed pairs** — paired slots (e.g. `A5` + `B6`) are staffed by the
   same anchor.

## Install

```bash
pip install .
# or, for development:
pip install -e ".[dev]"
```

## Use

```bash
roster-check examples/roster.example.json
# OK: roster satisfies every rule.
```

Exit code is `0` when the roster passes and `1` when it does not, so the
checker drops straight into a pre-publish script or CI step.

Rule thresholds are flags:

```bash
roster-check roster.json --max-sessions 2 --max-minutes 360 --min-rest 60 --max-rest 180
```

Or from Python:

```python
import json
from roster_checker import Roster, Rules, check

roster = Roster.from_dict(json.load(open("roster.json", encoding="utf-8")))
report = check(roster, Rules(max_sessions_per_day=2))
print(report.render())
```

## Roster format

```json
{
  "rooms": [
    {"id": "A", "open": "07:00", "close": "01:00", "allow_gaps": false},
    {"id": "C", "open": "10:00", "close": "22:00", "allow_gaps": true}
  ],
  "slots": [
    {"id": "A1", "room": "A", "start": "07:00", "end": "10:00", "anchor": "anchor-h"},
    {"id": "A5", "room": "A", "start": "19:00", "end": "22:00", "anchor": "anchor-a"},
    {"id": "B6", "room": "B", "start": "23:00", "end": "02:00", "anchor": "anchor-a"}
  ],
  "pairs": [["A5", "B6"]]
}
```

- Times are `HH:MM`. An end time earlier than its start means next day
  (`"22:00"` → `"01:00"` is a 3-hour slot).
- `anchor: null` marks an unstaffed slot.
- See [`examples/roster.example.json`](examples/roster.example.json) for a
  full three-room day.

## Tests

```bash
pytest
```

## Background

Built from the scheduling rules of a real three-room livestream
operation (16 slots a day, 8 anchors, fixed letter pairings), where a
single missed constraint means a room goes dark or an anchor works a
third session. The checker exists so the roster is verified against
every hard rule at once before it is published.

## License

MIT

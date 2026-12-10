"""Dropdown choices for physical set boxes, numbered upwards from the bottom."""

import re

from models import User_Set, db

from services.collection_quantity_service import parse_integer

FIELDS = ("storage_tower", "storage_position")
MAX_COORDINATE = 1000


class InvalidStorageSelection(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


def coordinates(location):
    match = re.fullmatch(r"Turm ([0-9]+) / Position ([0-9]+) von unten", location or "")
    if match:
        tower, position = map(int, match.groups())
        if 1 <= tower <= MAX_COORDINATE and 1 <= position <= MAX_COORDINATE:
            return tower, position
    return None


def selection(location):
    parsed = coordinates(location)
    values = (
        tuple(map(str, parsed))
        if parsed
        else (("legacy", "legacy") if location else ("", ""))
    )
    return dict(zip(FIELDS, values, strict=True))


def normalize_selection(fields, current):
    for field in FIELDS:
        if field not in fields:
            raise InvalidStorageSelection(
                field, "Bitte Turm und Position gemeinsam wählen."
            )
    tower, position = (fields[field] for field in FIELDS)
    if tower == position == "":
        return {field: "" for field in FIELDS}, ""
    if tower == position == "legacy" and current and not coordinates(current):
        return {field: "legacy" for field in FIELDS}, current
    result = {}
    for field in FIELDS:
        try:
            value = parse_integer(fields[field])
            if not 1 <= value <= MAX_COORDINATE:
                raise ValueError("Out of range")
        except ValueError as error:
            raise InvalidStorageSelection(
                field, "Bitte eine gültige Auswahl zwischen 1 und 1000 treffen."
            ) from error
        result[field] = str(value)
    return (
        result,
        f"Turm {int(result['storage_tower']):02d} / Position {int(result['storage_position']):02d} von unten",
    )


def location_form(user_set, drafts):
    saved = selection(user_set.storage_location)
    selected = {field: str(drafts.get(field, saved[field])) for field in FIELDS}
    known = [
        coordinates(row[0]) for row in db.session.query(User_Set.storage_location).all()
    ]
    known = [value for value in known if value is not None]
    maximum_tower = max([28, *(value[0] for value in known)])
    maximum_position = max([14, *(value[1] for value in known)])
    for field, initial in (
        ("storage_tower", maximum_tower),
        ("storage_position", maximum_position),
    ):
        if (
            len(selected[field]) <= 4
            and selected[field].isascii()
            and selected[field].isdigit()
        ):
            initial = max(initial, min(int(selected[field]), MAX_COORDINATE))
        if field == "storage_tower":
            maximum_tower = initial
        else:
            maximum_position = initial
    return {
        "saved": saved,
        "selected": selected,
        "towers": range(1, min(maximum_tower + 1, MAX_COORDINATE) + 1),
        "positions": range(1, min(maximum_position + 1, MAX_COORDINATE) + 1),
        "legacy": user_set.storage_location
        if saved["storage_tower"] == "legacy"
        else None,
    }

"""Reverse photo positions using the complete physical tower heights, including gaps."""

import re


TOWER_HEIGHTS = {
    **dict.fromkeys(range(1, 16), 14),
    16: 4, 17: 13, 18: 13, 19: 14, 20: 12, 21: 11, 22: 4,
    23: 6, 24: 9, 25: 9, 26: 9, 27: 9, 28: 10,
}


def upgrade(connection):
    columns = {row[1] for row in connection.execute("PRAGMA table_info(user_sets)")}
    if "storage_location" not in columns:
        return
    candidates = []
    uncertain_towers = set()
    for identifier, location in connection.execute(
        "SELECT id, storage_location FROM user_sets WHERE storage_location IS NOT NULL"
    ):
        match = re.fullmatch(r"Turm ([0-9]+) / Position ([0-9]+) von oben", location)
        if not match:
            continue
        tower, position = map(int, match.groups())
        height = TOWER_HEIGHTS.get(tower)
        if height is None:
            continue
        if not 1 <= position <= height:
            uncertain_towers.add(tower)
        candidates.append((identifier, location, tower, position, height))
    for identifier, old, tower, position, height in candidates:
        if tower not in uncertain_towers:
            bottom = height + 1 - position
            connection.execute(
                "UPDATE user_sets SET storage_location=? WHERE id=? AND storage_location=?",
                (f"Turm {tower:02d} / Position {bottom:02d} von unten", identifier, old),
            )

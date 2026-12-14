"""Compare physical observations with one consistent snapshot of set-box locations."""

from collections import Counter, defaultdict

from models import db

from services import set_location_batch_service as locations
from services.set_storage_service import MAX_COORDINATE, coordinates


def _validate(tower, observations):
    locations._integer(tower, "tower", 1, MAX_COORDINATE)
    if not isinstance(observations, list) or len(observations) > locations.MAX_BATCH:
        raise locations.LocationBatchError(
            400, "invalid_observations", "Bitte bis zu 500 Beobachtungen angeben."
        )
    for item in observations:
        if (
            not isinstance(item, dict)
            or "position" not in item
            or item.keys() - {"box_id", "set_num", "position"}
        ):
            raise locations.LocationBatchError(
                400, "invalid_fields", "Ungültige Beobachtungsfelder."
            )
        locations._integer(item["position"], "position", 1, MAX_COORDINATE)
        if "box_id" in item:
            locations._integer(item["box_id"], "box_id", 1, locations.MAX_BOX_ID)
        if "set_num" in item:
            locations._set_number(item["set_num"])


def _identify(item, boxes, by_set):
    if "box_id" in item:
        row = boxes.get(item["box_id"])
        if row is None:
            return "unknown_box", []
        if "set_num" in item and item["set_num"] != row.set_num:
            return "set_mismatch", [row.id]
        return "identified", [row.id]
    if "set_num" not in item:
        return "unreadable", []
    candidates = by_set.get(item["set_num"], [])
    if len(candidates) == 1:
        return "identified", candidates
    return ("ambiguous" if candidates else "unknown_set"), candidates


def reconcile(tower, observations):
    """Audit the stored tower and resolve partial observations without recording a plan."""
    _validate(tower, observations)
    with db.engine.connect() as connection:
        boxes = locations._boxes(connection)
    by_set = defaultdict(list)
    occupants = defaultdict(list)
    for row in boxes.values():
        by_set[row.set_num].append(row.id)
        place = coordinates(row.storage_location)
        if place and place[0] == tower:
            occupants[place[1]].append(row.id)

    results = []
    identified = Counter()
    for item in observations:
        status, box_ids = _identify(item, boxes, by_set)
        results.append({**item, "status": status, "box_ids": box_ids})
        if status == "identified":
            identified[box_ids[0]] += 1

    changes = []
    for result in results:
        if result["status"] != "identified":
            continue
        box = result["box_ids"][0]
        position = result["position"]
        row = boxes[box]
        result["current_location"] = row.storage_location
        if identified[box] > 1:
            result["status"] = "duplicate_box"
        elif box in occupants.get(position, ()):
            result["status"] = "match"
        else:
            result["status"] = "move"
            changes.append(
                {
                    "box_id": box,
                    "set_num": row.set_num,
                    "tower": tower,
                    "position": position,
                }
            )

    conflicts = []
    if any(item["status"] not in {"move", "match"} for item in results):
        changes = []
    elif changes:
        # Reuse the preview's final-state check, including swaps and legacy shared places.
        reviewed = locations._review(boxes, locations._targets(changes))
        try:
            locations._check_final_occupancy(boxes, reviewed)
        except locations.LocationBatchError as error:
            conflicts.append({"code": error.code, **error.details})
            changes = []

    stored = [
        {"position": position, "box_id": box, "set_num": boxes[box].set_num}
        for position, ids in sorted(occupants.items())
        for box in ids
    ]
    return {
        "tower": tower,
        "observations": results,
        "stored": stored,
        "unobserved_box_ids": [
            row["box_id"] for row in stored if row["box_id"] not in identified
        ],
        "shared_positions": [
            {"position": position, "box_ids": ids}
            for position, ids in sorted(occupants.items())
            if len(ids) > 1
        ],
        "conflicts": conflicts,
        "changes": changes,
    }

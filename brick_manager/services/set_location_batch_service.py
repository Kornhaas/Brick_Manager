"""Review physical set-box moves and apply the reviewed snapshot atomically."""

import json
import time
import uuid
from collections import defaultdict

from models import db
from sqlalchemy import bindparam, select

from services.set_storage_service import (
    MAX_COORDINATE,
    coordinates,
    normalize_selection,
)

MAX_BATCH = 500
PLAN_LIFETIME = 24 * 60 * 60
MAX_BOX_ID = 2**63 - 1


class LocationBatchError(ValueError):
    """Expected input or collection conflict suitable for returning to clients."""

    def __init__(self, status, code, message, **details):
        super().__init__(message)
        self.status = status
        self.code = code
        self.details = details


def _integer(value, field, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise LocationBatchError(
            400, "invalid_field", f"Ungültiger Wert für {field}.", field=field
        )
    return value


def _set_number(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise LocationBatchError(400, "invalid_field", "Setnummer ist ungültig.")
    return value


def _boxes(connection, box_id=None, set_num=None):
    table = db.metadata.tables["user_sets"].c
    query = select(table.id, table.set_num, table.storage_location).order_by(table.id)
    if box_id is not None:
        query = query.where(table.id == _integer(box_id, "box_id", 1, MAX_BOX_ID))
    if set_num is not None:
        query = query.where(table.set_num == _set_number(set_num))
    return {row.id: row for row in connection.execute(query)}


def list_locations(*, box_id=None, set_num=None, tower=None, offset=0, limit=100):
    """Page a single ordered snapshot, including unassigned and free-text places."""
    _integer(offset, "offset", 0, MAX_BOX_ID)
    _integer(limit, "limit", 1, MAX_BATCH)
    if tower is not None:
        _integer(tower, "tower", 1, MAX_COORDINATE)
    items = []
    with db.engine.connect() as connection:
        boxes = _boxes(connection, box_id, set_num)
    for row in boxes.values():
        number, position = coordinates(row.storage_location) or (None, None)
        if tower is None or tower == number:
            items.append(
                {
                    "box_id": row.id,
                    "set_num": row.set_num,
                    "storage_location": row.storage_location,
                    "tower": number,
                    "position": position,
                }
            )
    end = offset + limit
    return {
        "items": items[offset:end],
        "offset": offset,
        "limit": limit,
        "total": len(items),
        "next_offset": end if end < len(items) else None,
    }


def _targets(changes):
    if not isinstance(changes, list) or not 1 <= len(changes) <= MAX_BATCH:
        raise LocationBatchError(
            400, "invalid_changes", "Bitte zwischen 1 und 500 Boxen angeben."
        )
    targets = {}
    required = {"box_id", "tower", "position"}
    for item in changes:
        if not isinstance(item, dict) or not required <= item.keys() <= required | {
            "set_num"
        }:
            raise LocationBatchError(
                400, "invalid_fields", "Ungültige Änderungsfelder."
            )
        box = _integer(item["box_id"], "box_id", 1, MAX_BOX_ID)
        if box in targets:
            raise LocationBatchError(
                409, "duplicate_box", "Box mehrfach angegeben.", box_id=box
            )
        fields = {
            "storage_tower": _integer(item["tower"], "tower", 1, MAX_COORDINATE),
            "storage_position": _integer(
                item["position"], "position", 1, MAX_COORDINATE
            ),
        }
        _, label = normalize_selection(fields, None)
        expected = _set_number(item["set_num"]) if "set_num" in item else None
        targets[box] = (expected, label)
    return targets


def _review(boxes, targets):
    changes = []
    for box, (set_num, target) in targets.items():
        row = boxes.get(box)
        if row is None:
            raise LocationBatchError(404, "unknown_box", "Unbekannte Box.", box_id=box)
        if set_num is not None and row.set_num != set_num:
            raise LocationBatchError(
                409, "set_mismatch", "Setnummer passt nicht zur Box.", box_id=box
            )
        changes.append(
            {
                "box_id": box,
                "set_num": row.set_num,
                "before": row.storage_location,
                "after": target,
            }
        )
    return changes


def _check_final_occupancy(boxes, changes):
    # Judge the final layout, so occupants moving out in the same batch do not
    # block swaps. Historically shared places may remain occupied as before.
    destinations = {entry["box_id"]: entry["after"] for entry in changes}
    arrivals = set()
    occupants = defaultdict(list)
    for box, row in boxes.items():
        old = coordinates(row.storage_location)
        new = coordinates(destinations[box]) if box in destinations else old
        if new is not None:
            occupants[new].append(box)
            if new != old:
                arrivals.add(new)
    for tower, position in sorted(arrivals):
        ids = occupants[tower, position]
        if len(ids) > 1:
            raise LocationBatchError(
                409,
                "occupied_position",
                "Der Zielplatz wäre mehrfach belegt.",
                tower=tower,
                position=position,
                box_ids=ids,
            )


def preview(changes):
    """Save only the proposal, including exact raw labels for legacy positions."""
    targets = _targets(changes)
    plans = db.metadata.tables["set_location_plans"]
    plan_id = str(uuid.uuid4())
    with db.engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        boxes = _boxes(connection)
        reviewed = _review(boxes, targets)
        _check_final_occupancy(boxes, reviewed)
        now = int(time.time())
        # Retain expired, unapplied plans for one extra day to provide a clear
        # expiry response. Applied plans are permanent historical receipts.
        connection.execute(
            plans.delete().where(
                plans.c.applied_at.is_(None),
                plans.c.created_at <= now - 2 * PLAN_LIFETIME,
            )
        )
        connection.execute(
            plans.insert().values(
                plan_id=plan_id,
                created_at=now,
                changes_json=json.dumps(reviewed, ensure_ascii=False),
            )
        )
    return {
        "plan_id": plan_id,
        "changes": reviewed,
        "count": len(reviewed),
        "expires_at": now + PLAN_LIFETIME,
    }


def _apply_review(connection, reviewed):
    boxes = _boxes(connection)
    for entry in reviewed:
        row = boxes.get(entry["box_id"])
        if row is None or (row.set_num, row.storage_location) != (
            entry["set_num"],
            entry["before"],
        ):
            raise LocationBatchError(
                409,
                "stale_plan",
                "Box wurde seit der Vorschau geändert.",
                box_id=entry["box_id"],
            )
    _check_final_occupancy(boxes, reviewed)
    sets = db.metadata.tables["user_sets"]
    edits = [
        {"box_id": row["box_id"], "destination": row["after"]}
        for row in reviewed
        if row["after"] != row["before"]
    ]
    if edits:
        connection.execute(
            sets.update()
            .where(sets.c.id == bindparam("box_id"))
            .values(storage_location=bindparam("destination")),
            edits,
        )


def apply(plan_id, confirmed):
    """Apply one stored plan. A retry returns its original receipt."""
    if confirmed is not True:
        raise LocationBatchError(
            400, "confirmation_required", "Bitte die geprüfte Vorschau bestätigen."
        )
    try:
        if not isinstance(plan_id, str) or str(uuid.UUID(plan_id)) != plan_id:
            raise ValueError
    except ValueError as exc:
        raise LocationBatchError(400, "invalid_plan_id", "Ungültige Plan-ID.") from exc
    plans = db.metadata.tables["set_location_plans"]
    with db.engine.begin() as connection:
        # Acquire the SQLite writer lock before checking sources or destinations.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        plan = connection.execute(
            select(plans).where(plans.c.plan_id == plan_id)
        ).one_or_none()
        if plan is None:
            raise LocationBatchError(404, "unknown_plan", "Vorschau nicht gefunden.")
        changes = json.loads(plan.changes_json)
        applied_at = plan.applied_at
        already_applied = applied_at is not None
        if applied_at is None:
            applied_at = int(time.time())
            if applied_at >= plan.created_at + PLAN_LIFETIME:
                raise LocationBatchError(
                    410, "expired_plan", "Vorschau ist abgelaufen."
                )
            _apply_review(connection, changes)
            connection.execute(
                plans.update()
                .where(plans.c.plan_id == plan_id)
                .values(applied_at=applied_at)
            )
    return {
        "plan_id": plan_id,
        "changes": changes,
        "count": len(changes),
        "applied_at": applied_at,
        "already_applied": already_applied,
    }

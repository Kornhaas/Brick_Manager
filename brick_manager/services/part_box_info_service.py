"""Read and compare the loose inventory directly assigned to a physical box."""

from models import PartStorage, RebrickableColors, RebrickableParts, StorageUnit, db
from sqlalchemy import func, select

from services.set_location_batch_service import LocationBatchError


def box_info(address):
    child_units = []
    if "unit_id" in address:
        unit = db.session.get(StorageUnit, address["unit_id"])
        if unit is None:
            raise LocationBatchError(404, "box_not_found", "Unbekannte Teilebox.")
        address = {
            **address,
            "label": unit.label,
            "contents_complete": unit.contents_complete,
        }
        child_units = [
            {"unit_id": child.id, "label": child.label}
            for child in db.session.execute(
                select(StorageUnit.id, StorageUnit.label)
                .where(StorageUnit.host_unit_id == unit.id)
                .order_by(StorageUnit.ordinal, StorageUnit.id)
            )
        ]
        filters = [PartStorage.storage_unit_id == unit.id]
    else:
        filters = [
            PartStorage.storage_unit_id.is_(None),
            PartStorage.location == address["location"],
            PartStorage.level == address["level"],
            PartStorage.box == address["box"],
        ]

    query = (
        select(
            PartStorage.part_num,
            PartStorage.color_id,
            RebrickableParts.name.label("part_name"),
            RebrickableColors.name.label("color_name"),
            func.sum(PartStorage.quantity).label("known_total"),
            (func.count() - func.count(PartStorage.quantity)).label("unknown_rows"),
        )
        .select_from(PartStorage)
        .outerjoin(RebrickableParts, PartStorage.part_num == RebrickableParts.part_num)
        .outerjoin(RebrickableColors, PartStorage.color_id == RebrickableColors.id)
        .where(*filters)
        .group_by(
            PartStorage.part_num,
            PartStorage.color_id,
            RebrickableParts.name,
            RebrickableColors.name,
        )
        .order_by(PartStorage.part_num, PartStorage.color_id)
    )
    items = [
        {
            "part_num": row.part_num,
            "color_id": row.color_id,
            "part_name": row.part_name,
            "color_name": row.color_name,
            "quantity": None if row.unknown_rows else row.known_total,
            "known_quantity": row.known_total or 0,
            "unknown_rows": row.unknown_rows,
        }
        for row in db.session.execute(query)
    ]
    if "unit_id" not in address and not items:
        raise LocationBatchError(404, "box_not_found", "Unbekannte Teilebox.")
    return {"address": address, "items": items, "child_units": child_units}


def reconcile(address, observations):
    if not isinstance(observations, list) or len(observations) > 500:
        raise LocationBatchError(
            400, "invalid_observations", "Erwartet werden bis zu 500 Zählungen."
        )
    info = box_info(address)
    remaining = {(row["part_num"], row["color_id"]): row for row in info["items"]}
    results = []
    seen = set()
    for row in observations:
        if not isinstance(row, dict) or set(row) != {
            "part_num",
            "color_id",
            "quantity",
        }:
            raise LocationBatchError(400, "invalid_observation", "Ungültige Zählung.")
        part, color, count = row["part_num"], row["color_id"], row["quantity"]
        if not isinstance(part, str) or not part.strip() or len(part) > 200:
            raise LocationBatchError(400, "invalid_part", "Ungültige Teilenummer.")
        if color is not None and (
            type(color) is not int or not -(2**31) <= color < 2**31
        ):
            raise LocationBatchError(400, "invalid_color", "Ungültige Farbnummer.")
        if type(count) is not int or not 0 <= count < 2**31:
            raise LocationBatchError(400, "invalid_quantity", "Ungültige Menge.")
        key = (part, color)
        if key in seen:
            raise LocationBatchError(
                400,
                "duplicate_observation",
                "Teil und Farbe wurden mehrfach angegeben.",
            )
        seen.add(key)
        recorded = remaining.pop(key, None)
        expected = recorded["quantity"] if recorded else None
        if recorded is None:
            status = "not_recorded"
        elif expected is None:
            status = "quantity_unknown"
        elif expected == count:
            status = "match"
        else:
            status = "different"
        results.append(
            {
                **row,
                "status": status,
                "recorded_quantity": expected,
                "difference": None if expected is None else count - expected,
            }
        )
    return {
        "address": info["address"],
        "child_units": info["child_units"],
        "observations": results,
        "unobserved": list(remaining.values()),
    }

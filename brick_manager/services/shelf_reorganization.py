"""Review a complete legacy shelf before changing addresses, never quantities."""

import json
import time
from uuid import uuid4

from models import (
    ConfigSettings,
    LegacyStorageMapping,
    PartStorage,
    RebrickableParts,
    SetLocationPlan,
    StorageLocation,
    StoragePlacement,
    db,
)
from werkzeug.exceptions import BadRequest, Conflict

from services import label_queue_service as labels
from services.set_location_batch_service import PLAN_LIFETIME, LocationBatchError
from services.storage_service import _unreserved


def _text(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or value != value.strip()
        or len(value) > 200
        or not value.isprintable()
        or value in {"?", "-"}
    ):
        raise BadRequest("Eindeutige, lesbare Kennung erforderlich.")
    return value


def _list(values):
    if not isinstance(values, list) or not 1 <= len(values) <= 500:
        raise BadRequest("1 bis 500 Boxen erforderlich.")
    return values


def _parts(value):
    if not isinstance(value, list):
        return [_text(value)]
    if not 1 <= len(value) <= 500:
        raise BadRequest("1 bis 500 Teilenummern je Box erforderlich.")
    parts = [_text(part) for part in value]
    if len(set(parts)) != len(parts):
        raise BadRequest("Doppelte Teilenummer in einer Box.")
    return parts


def _targets(boxes):
    destinations = {}
    seen = set()
    for item in _list(boxes):
        if not isinstance(item, dict) or set(item) != {"box", "part_num"}:
            raise BadRequest("Box und Teilenummer erforderlich.")
        box = _text(item["box"])
        if box in seen:
            raise BadRequest("Doppelte Box.")
        seen.add(box)
        for part in _parts(item["part_num"]):
            if part in destinations:
                raise BadRequest("Mehrdeutige Teilenummer: " + part)
            destinations[part] = box
    parts = list(destinations)
    for start in range(0, len(parts), 500):
        batch = parts[start : start + 500]
        known = {
            p
            for (p,) in db.session.query(RebrickableParts.part_num).filter(
                RebrickableParts.part_num.in_(batch)
            )
        }
        if missing := set(batch) - known:
            raise BadRequest("Unbekannte Teilenummer: " + min(missing))
    return destinations


def _rows(address):
    racks = db.session.query(StorageLocation.id).filter_by(
        kind="rack", label=address["location"]
    )
    shelves = db.session.query(StorageLocation.id).filter(
        StorageLocation.kind == "shelf",
        StorageLocation.label == address["level"],
        StorageLocation.parent_id.in_(racks),
    )
    rows = PartStorage.query.filter_by(**address).order_by(PartStorage.id).all()
    if (
        any(r.storage_unit_id is not None for r in rows)
        or StoragePlacement.query.filter(StoragePlacement.shelf_id.in_(shelves)).first()
    ):
        raise LocationBatchError(
            409,
            "structured_shelf",
            "Fach mit Lager-IDs bitte in der Lagerverwaltung bearbeiten.",
        )
    return rows


def _review(address, boxes, queue_labels) -> dict:
    if type(queue_labels) is not bool:
        raise BadRequest("queue_labels muss ein Wahrheitswert sein.")
    destinations = _targets(boxes)
    rows = _rows(address)
    try:
        _unreserved(storage_ids=[r.id for r in rows])
    except Conflict as exc:
        raise LocationBatchError(409, "reserved", exc.description) from exc
    existing = {}
    for row in rows:
        existing.setdefault(row.part_num, set()).add(row.box)
    changes = []
    for row in rows:
        new = destinations.get(row.part_num)
        if new and len(existing[row.part_num]) > 1:
            raise LocationBatchError(
                409, "ambiguous_part", "Teil in mehreren Boxen: " + row.part_num
            )
        changes.append(
            dict(
                id=row.id,
                revision=row.revision,
                part_num=row.part_num,
                color_id=row.color_id,
                quantity=row.quantity,
                before=row.box,
                after=new,
            )
        )
    for part, box in destinations.items():
        if part not in existing:
            changes.append(
                dict(id=None, part_num=part, before=None, after=box, quantity=None)
            )
    obsolete = []
    for box in sorted({r.box for r in rows if r.box} - set(destinations.values())):
        mark = ConfigSettings.query.filter_by(
            key=labels._key(dict(address, box=box))
        ).first()
        if mark:
            obsolete.append(
                dict(box=box, generation=json.loads(mark.value)["generation"])
            )
    return dict(
        address=address,
        boxes=boxes,
        queue_labels=queue_labels,
        changes=changes,
        removed_marks=obsolete,
        label_format="avery_3657" if queue_labels else None,
    )


def preview(location, level, boxes, queue_labels):
    address = dict(location=_text(location), level=_text(level))
    review = _review(address, boxes, queue_labels)
    return _save(review)


def _save(review):
    now = int(time.time())
    SetLocationPlan.query.filter(
        SetLocationPlan.applied_at.is_(None),
        SetLocationPlan.created_at <= now - 2 * PLAN_LIFETIME,
    ).delete()
    identifier = "shelf-" + uuid4().hex
    plan = SetLocationPlan()
    plan.plan_id = identifier
    plan.created_at = now
    plan.changes_json = json.dumps(review)
    db.session.add(plan)
    db.session.commit()
    return dict(plan_id=identifier, **review)


def _queue(address, boxes):
    for box in boxes:
        labels.stage_label(dict(address, box=box), "avery_3657")
    return dict(queued=len(boxes), label_format="avery_3657")


def _lock(confirmed):
    if confirmed is not True:
        raise BadRequest("Bitte zuerst ausdrücklich bestätigen.")
    db.session.execute(db.text("BEGIN IMMEDIATE"))


def queue(location, level, boxes, confirmed):
    address = dict(location=_text(location), level=_text(level))
    names = [_text(box) for box in _list(boxes)]
    if len(set(names)) != len(names):
        raise BadRequest("Doppelte Box.")
    _lock(confirmed)
    if set(names) - {r.box for r in _rows(address)}:
        raise LocationBatchError(404, "box_not_found", "Unbekannte Box im Fach.")
    result = _queue(address, names)
    db.session.commit()
    return result


def apply(plan_id, confirmed):
    if not _text(plan_id).startswith("shelf-"):
        raise BadRequest("Fachplan erforderlich.")
    _lock(confirmed)
    plan = db.session.get(SetLocationPlan, plan_id)
    if plan is None:
        raise LocationBatchError(404, "unknown_plan", "Vorschau nicht gefunden.")
    review = json.loads(plan.changes_json)
    address, boxes, mark = review["address"], review["boxes"], review["queue_labels"]
    requests = review.get("reprints", [])
    receipt = dict(
        plan_id=plan_id, applied=True, queued=len(boxes) if mark else len(requests)
    )
    if plan.applied_at is not None:
        db.session.commit()
        return receipt
    now = int(time.time())
    snapshot = {
        k: v for k, v in review.items() if k not in ("reprints", "observations")
    }
    if now >= plan.created_at + PLAN_LIFETIME or snapshot != _review(
        address, boxes, mark
    ):
        raise LocationBatchError(
            409, "stale_plan", "Fach geändert oder Plan abgelaufen. Vorschau erneuern."
        )
    for change in review["changes"]:
        box = change["after"]
        if change["id"] is None:
            added = PartStorage(**address)
            added.box = box
            added.part_num = change["part_num"]
            db.session.add(added)
            continue
        if box and box == change["before"]:
            continue
        row = db.session.get(PartStorage, change["id"])
        if row is None:
            raise LocationBatchError(409, "stale_plan", "Bestand hat sich geändert.")
        mapping = db.session.get(LegacyStorageMapping, row.id)
        if mapping:
            if mapping.confirmed or mapping.storage_unit_id is not None:
                raise LocationBatchError(
                    409, "linked", "Bestätigte Zuordnung vorhanden."
                )
            db.session.delete(mapping)
        if box is None:
            row.location = row.level = None
        row.box = box
        row.revision += 1
        row.label_printed = False
        row.migration_status = "unresolved"
    for entry in review["removed_marks"]:
        ConfigSettings.query.filter_by(
            key=labels._key(dict(address, box=entry["box"]))
        ).delete()
    if mark:
        _queue(address, [item["box"] for item in boxes])
    for item in requests:
        labels.stage_label(dict(address, box=item["box"]), item["label_format"])
    plan.applied_at = now
    db.session.commit()
    return receipt


FORMATS = {"small": "avery_3657", "large": "avery_3474"}
CONDITIONS = (
    "good",
    "handwritten",
    "damaged",
    "missing",
    "incorrect",
    "illegible",
    "unknown",
)


def photo_preview(location, level, observations, complete, renumber):
    """Client sends visible facts in counting order. Only complete reviews are actionable."""
    address = dict(location=_text(location), level=_text(level))
    if type(complete) is not bool or type(renumber) is not bool:
        raise BadRequest("Vollständigkeit und Nummerierung ausdrücklich angeben.")
    issues = [] if complete else ["Fach nicht vollständig sichtbar."]
    boxes = []
    requests = []
    seen = set()
    for pos, item in enumerate(_list(observations), 1):
        if not isinstance(item, dict) or set(item) != {
            "box",
            "part_num",
            "label_box",
            "label_part",
            "condition",
            "size",
        }:
            raise BadRequest("Ungültige Fotobeobachtung.")
        for field in ("box", "label_box"):
            if item[field] is not None:
                _text(item[field])
        parts = _parts(item["part_num"]) if item["part_num"] is not None else []
        printed = _parts(item["label_part"]) if item["label_part"] is not None else []
        size, condition = item["size"], item["condition"]
        if size not in ("small", "large", "unknown") or condition not in CONDITIONS:
            raise BadRequest("Ungültige Größe oder Etikettenbewertung.")
        box = str(pos) if renumber else item["box"]
        part = item["part_num"]
        if not box or not part or condition == "unknown":
            issues.append(f"Position {pos}: Zuordnung oder Etikett prüfen.")
            continue
        if box in seen:
            issues.append(f"Position {pos}: doppelte Boxnummer {box}.")
        seen.add(box)
        boxes.append(dict(box=box, part_num=part))
        reasons = [] if condition == "good" else [condition]
        if item["label_box"] != box:
            reasons.append("box_number")
        if set(printed) != set(parts):
            reasons.append("part_number")
        if reasons:
            if size == "unknown":
                issues.append(f"Box {box}: Etikettengröße klären.")
            else:
                requests.append(
                    dict(box=box, label_format=FORMATS[size], reasons=reasons)
                )
    if issues:
        return dict(
            plan_id=None,
            address=address,
            issues=issues,
            current=[
                dict(box=row.box, part_num=row.part_num) for row in _rows(address)
            ],
            reprints=requests,
            changes=[],
        )
    review = _review(address, boxes, False)
    previous = {}
    for change in review["changes"]:
        if change["before"] is not None:
            previous.setdefault(change["before"], set()).add(change["part_num"])
    differences = [
        dict(
            box=item["box"],
            stored=sorted(previous[item["box"]]),
            observed=item["part_num"],
        )
        for item in boxes
        if item["box"] in previous
        and previous[item["box"]] != set(_parts(item["part_num"]))
    ]
    return dict(
        _save(dict(review, observations=observations, reprints=requests)),
        check_contents=differences,
    )

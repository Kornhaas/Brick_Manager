"""Resolve selectable warehouse addresses to self-contained, printable QR labels."""

import json
from collections import defaultdict

from models import PartStorage, StorageLocation, StorageUnit, User_Set, db
from sqlalchemy import select

from services.set_storage_service import coordinates
from services.storage_service import _natural_label


def _code(*fields):
    return json.dumps(fields, ensure_ascii=False, separators=(",", ":"))


def _named(kind, label):
    return label if label.casefold().startswith(kind.casefold()) else f"{kind} {label}"


def _legacy_addresses(*columns):
    query = select(*columns).where(PartStorage.storage_unit_id.is_(None)).distinct()
    return [
        row for row in db.session.execute(query) if all(v and v.strip() for v in row)
    ]


def _rack_targets():
    locations = db.session.execute(
        select(
            StorageLocation.id,
            StorageLocation.parent_id,
            StorageLocation.kind,
            StorageLocation.label,
        ).order_by(StorageLocation.id)
    ).all()
    by_id = {location.id: location for location in locations}
    racks = defaultdict(list)
    shelves = defaultdict(list)
    rack_names = {}
    existing = set()
    for location in locations:
        if location.kind == "rack":
            key = f"rack:{location.id}"
            racks[location.label].append(key)
            parent = by_id.get(location.parent_id)
            name = _named("Regal", location.label)
            rack_names[key] = (
                f"{parent.label} / {name} (#{location.id})"
                if parent
                else f"{name} (#{location.id})"
            )
        elif location.kind == "shelf":
            rack = by_id.get(location.parent_id)
            if rack and rack.kind == "rack":
                existing.add((rack.label, location.label))
                shelves[f"rack:{rack.id}"].append(
                    (rack.label, location.label, location.id)
                )

    for rack_label, shelf_label in _legacy_addresses(
        PartStorage.location, PartStorage.level
    ):
        if (rack_label, shelf_label) in existing:
            continue
        matching = racks.get(rack_label, [])
        if len(matching) == 1:
            key = matching[0]
        else:
            key = _code("Regal", rack_label)
            rack_names[key] = f"{_named('Regal', rack_label)} (bisherige Adresse)"
        shelves[key].append((rack_label, shelf_label, None))

    targets = {}
    for key, rows in shelves.items():
        rows.sort(key=lambda row: (_natural_label(row[1]), row[1], row[2] or 0))
        targets[key] = (
            rack_names[key],
            [
                (
                    _code("Fach", shelf_id, rack, shelf),
                    f"{_named('Regal', rack)} / {_named('Fach', shelf)}",
                )
                for rack, shelf, shelf_id in rows
            ],
        )
    return targets


def _box_targets():
    targets = {}
    query = select(StorageUnit.id, StorageUnit.label).where(
        StorageUnit.active.is_(True)
    )
    for unit_id, name in db.session.execute(query):
        key = _code("Box", unit_id)
        caption = f"{_named('Box', name)} (#{unit_id})"
        targets[key] = (caption, [(key, caption)])
    for rack, shelf, box in _legacy_addresses(
        PartStorage.location, PartStorage.level, PartStorage.box
    ):
        key = _code("Boxplatz", rack, shelf, box)
        address = (
            f"{_named('Regal', rack)} / {_named('Fach', shelf)} / {_named('Box', box)}"
        )
        targets[key] = (f"{address} (bisherige Adresse)", [(key, address)])
    return targets


def _tower_targets():
    labels = db.session.scalars(select(User_Set.storage_location).distinct())
    towers = (place[0] for label in labels if (place := coordinates(label)))
    highest = max(28, max(towers, default=0))
    return {
        str(number): (f"Turm {number}", [(_code("Turm", number), f"Turm {number}")])
        for number in range(1, highest + 1)
    }


_TARGETS = {"rack": _rack_targets, "box": _box_targets, "tower": _tower_targets}


def _ordered(targets):
    return sorted(targets, key=lambda key: (_natural_label(targets[key][0]), key))


def options(kind):
    """Return display choices in physical label order, preserving leading zeros."""
    if kind not in _TARGETS:
        raise ValueError("Unbekannte Etikettenart.")
    targets = _TARGETS[kind]()
    return [(key, targets[key][0]) for key in _ordered(targets)]


def labels_for(kind, selected):
    """Resolve the complete request against current data before printing any label."""
    if kind not in _TARGETS or not isinstance(selected, list) or not selected:
        raise ValueError("Bitte eine gültige Etikettenauswahl treffen.")
    targets = _TARGETS[kind]()
    if any(not isinstance(key, str) or key not in targets for key in selected):
        raise ValueError(
            "Die Auswahl ist ungültig oder veraltet. Bitte erneut auswählen."
        )
    chosen = {key: targets[key] for key in selected}
    return [label for key in _ordered(chosen) for label in chosen[key][1]]

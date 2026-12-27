import json

import pytest
from models import PartStorage, StorageLocation, StorageUnit, User_Set, db
from services.warehouse_qr_targets import labels_for, options


def _legacy(rack, shelf, box):
    return PartStorage(part_num="3001", location=rack, level=shelf, box=box)


def _codes(kind, selected):
    return [json.loads(payload) for payload, _ in labels_for(kind, selected)]


def test_rack_includes_empty_structured_shelves_and_deduplicates_old_addresses():
    db.session.add_all(
        [
            StorageLocation(id=1, kind="zone", label="Aktiv"),
            StorageLocation(id=2, parent_id=1, kind="rack", label="01"),
            StorageLocation(id=4, parent_id=2, kind="shelf", label="3"),
            StorageLocation(id=5, parent_id=2, kind="shelf", label="2"),
            _legacy("01", "2", "7"),
            _legacy("01", "2", "8"),
            _legacy("01", "10", "4"),
            _legacy("01", "10", None),
            _legacy("09", "1", "3"),
            _legacy(None, None, "8"),
        ]
    )
    db.session.commit()
    choices = options("rack")
    assert len(choices) == 2
    key = next(value for value, text in choices if "Aktiv / Regal 01" in text)
    assert _codes("rack", [key, key]) == [
        ["Fach", 5, "01", "2"],
        ["Fach", 4, "01", "3"],
        ["Fach", None, "01", "10"],
    ]
    assert [caption for _, caption in labels_for("rack", [key])] == [
        "Regal 01 / Fach 2",
        "Regal 01 / Fach 3",
        "Regal 01 / Fach 10",
    ]
    legacy_key = next(value for value, text in choices if "09" in text)
    assert _codes("rack", [legacy_key]) == [["Fach", None, "09", "1"]]


def test_same_named_racks_have_distinct_codes_and_unassigned_legacy_choices():
    for zone_id, name in [(10, "Oben"), (20, "Unten")]:
        db.session.add_all(
            [
                StorageLocation(id=zone_id, kind="zone", label=name),
                StorageLocation(
                    id=zone_id + 1, parent_id=zone_id, kind="rack", label="A"
                ),
                StorageLocation(
                    id=zone_id + 2, parent_id=zone_id + 1, kind="shelf", label="Fach 1"
                ),
            ]
        )
    db.session.add_all([_legacy("A", "Fach 1", "3"), _legacy("A", "Fach 9", "2")])
    db.session.commit()
    opts = options("rack")
    assert len(opts) == 3
    codes = _codes("rack", [key for key, _ in opts])
    assert ["Fach", 12, "A", "Fach 1"] in codes
    assert ["Fach", 22, "A", "Fach 1"] in codes
    assert ["Fach", None, "A", "Fach 9"] in codes


def test_box_ids_survive_rename_and_legacy_addresses_preserve_special_characters():
    address = ("Halle / Ü", 'Fach "4"', "7&8")
    unit = StorageUnit(id=3, label="09")
    db.session.add_all(
        [
            unit,
            StorageUnit(id=4, label="09", active=False),
            _legacy(*address),
            _legacy(*address),
            _legacy("Halle", None, "9"),
        ]
    )
    db.session.commit()
    opts = options("box")
    assert len(opts) == 2
    unit_key = next(value for value, caption in opts if "#3" in caption)
    legacy_key = next(
        value for value, caption in opts if "bisherige Adresse" in caption
    )
    unit.label = "Box B"
    db.session.commit()
    assert _codes("box", [unit_key]) == [["Box", 3]]
    assert _codes("box", [legacy_key]) == [["Boxplatz", *address]]
    assert labels_for("box", [unit_key])[0][1] == "Box B (#3)"
    with pytest.raises(ValueError):
        labels_for("box", [unit_key, "stale"])


def test_tower_selection_matches_storage_dropdown_and_stale_selection_fails():
    assert len(options("tower")) == 28
    db.session.add_all(
        [
            User_Set(
                set_num="123-1", storage_location="Turm 35 / Position 04 von unten"
            ),
            User_Set(set_num="234-1", storage_location="Alte Beschriftung"),
        ]
    )
    db.session.commit()
    assert options("tower")[-1] == ("35", "Turm 35")
    assert _codes("tower", ["35", "2", "2"]) == [["Turm", 2], ["Turm", 35]]
    for kind, selection in [("tower", []), ("tower", ["999"]), ("other", ["28"])]:
        with pytest.raises(ValueError):
            labels_for(kind, selection)

# pyright: reportArgumentType=false, reportCallIssue=false
"""Versioned, authenticated JSON API for desktop and trusted LAN clients."""

from __future__ import annotations

from typing import cast

from flask import Blueprint, current_app, jsonify, request
from models import PartStorage, RebrickableParts, User_Parts, User_Set, db
from services.bricklink_lookup import LookupUnavailable, resolve_bricklink
from services.category_shelves import category_shelves
from services.label_queue_service import stage_label
from services.scanner_storage import (
    next_box_number,
    occupied_box_numbers,
    register_scanner_variant,
    storage_family,
)
from services.storage_service import content_dict, legacy_guard
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
from werkzeug.exceptions import Conflict

from routes.api_auth import require_bearer_key

client_api_bp = Blueprint("client_api", __name__, url_prefix="/api/v1")


@client_api_bp.before_request
def require_client_api_key():
    """Fail closed unless a dedicated client API key is configured."""
    return require_bearer_key("BRICK_MANAGER_CLIENT_API_KEY", "Client API")


@client_api_bp.get("/parts/<part_num>")
def get_part(part_num: str):
    """Return one catalog part together with its category metadata."""
    catalog = RebrickableParts.query.options(joinedload(RebrickableParts.category))
    part = catalog.filter_by(part_num=part_num).first()
    if part is None:
        try:
            canonical = resolve_bricklink(
                part_num, current_app.config.get("REBRICKABLE_TOKEN")
            )
        except LookupUnavailable:
            return jsonify({"error": "Part lookup unavailable"}), 503
        if canonical:
            part = catalog.filter_by(part_num=canonical).first()
    if part is None:
        return jsonify({"error": "Part not found"}), 404

    return jsonify(
        {
            "part_num": part.part_num,
            "name": part.name,
            "part_cat_id": part.part_cat_id,
            "category_name": part.category.name if part.category else None,
            "storage_family": storage_family(part.part_num),
            "category_shelves": category_shelves(part) if part.category else [],
            "part_material": part.part_material,
            "part_img_url": part.part_img_url,
            "part_url": part.part_url,
        }
    )


@client_api_bp.get("/parts/<part_num>/sets")
def get_sets_for_part(part_num: str):
    """List owned sets that contain a part, optionally filtered by color."""
    color_id = _optional_int(request.args.get("color_id"))
    if request.args.get("color_id") and color_id is None:
        return jsonify({"error": "color_id must be an integer"}), 400

    query = User_Parts.query.options(
        joinedload(User_Parts.user_set).joinedload(User_Set.template_set),
        joinedload(User_Parts.rebrickable_color),
    ).filter_by(part_num=part_num)
    if color_id is not None:
        query = query.filter_by(color_id=color_id)

    items = []
    for user_part in query.order_by(User_Parts.user_set_id).all():
        user_set = user_part.user_set
        if user_set is None:
            continue
        set_record = user_set.template_set
        color = user_part.rebrickable_color
        have = user_part.have_quantity or 0
        items.append(
            {
                "part_id": user_part.id,
                "user_set_id": user_set.id,
                "box_id": user_set.id,
                "set_num": user_set.set_num,
                "set_name": set_record.name if set_record else user_set.set_num,
                "set_img_url": set_record.img_url if set_record else None,
                "needed": user_part.quantity,
                "have": have,
                "missing": max(user_part.quantity - have, 0),
                "color_id": user_part.color_id,
                "color_name": color.name if color else None,
                "color_hex": color.rgb if color else None,
            }
        )
    return jsonify({"items": items})


@client_api_bp.get("/parts/<part_num>/storage")
def get_part_storage(part_num: str):
    """List storage locations for a part, optionally filtered by color."""
    color_id = _optional_int(request.args.get("color_id"))
    if request.args.get("color_id") and color_id is None:
        return jsonify({"error": "color_id must be an integer"}), 400

    query = PartStorage.query.filter_by(part_num=part_num)
    if color_id is not None:
        query = query.filter_by(color_id=color_id)
    items = [
        {
            "id": item.id,
            "part_num": item.part_num,
            "color_id": item.color_id,
            **{
                k: v
                for k, v in content_dict(item).items()
                if k
                in {
                    "location",
                    "level",
                    "box",
                    "storage_unit_id",
                    "quantity",
                    "revision",
                    "warehouse_url",
                    "address",
                }
            },
            "notes": item.notes,
            "label_printed": item.label_printed,
        }
        for item in query.order_by(PartStorage.id).all()
    ]
    return jsonify({"items": items})


@client_api_bp.put("/user-parts/<int:user_part_id>/quantity")
def update_user_part_quantity(user_part_id: int):
    """Update the recorded owned quantity for one part in a user set."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON object is required"}), 400
    quantity = payload.get("have_quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
        return jsonify({"error": "have_quantity must be a non-negative integer"}), 400

    user_part = db.session.get(User_Parts, user_part_id)
    if user_part is None:
        return jsonify({"error": "User part not found"}), 404

    user_part.have_quantity = min(quantity, user_part.quantity)
    if not _commit_or_respond():
        return jsonify({"error": "Unable to update user part"}), 500
    return jsonify(
        {
            "part_id": user_part.id,
            "have_quantity": user_part.have_quantity,
            "quantity": user_part.quantity,
            "missing": max(user_part.quantity - user_part.have_quantity, 0),
        }
    )


@client_api_bp.get("/storage/next-box")
def suggest_next_box():
    location = request.args.get("location", "").strip()
    level = request.args.get("level", "").strip()
    if not location or not level or len(location) > 200 or len(level) > 200:
        return jsonify({"error": "Regal und Fach sind erforderlich."}), 400
    response = jsonify({"box": next_box_number(location, level)})
    response.cache_control.no_store = True
    return response


@client_api_bp.put("/parts/<part_num>/storage/assignment")
def assign_scanner_storage(part_num: str):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON object is required"}), 400
    label_format = payload.get("label_format")
    if label_format not in (None, "avery_3474", "avery_3657"):
        return jsonify({"error": "Ungültiges Etikettenformat."}), 400
    require_free = payload.get("require_free", False)
    if not isinstance(require_free, bool):
        return jsonify({"error": "require_free must be a boolean"}), 400
    address = {key: payload.get(key) for key in ("location", "level", "box")}
    if not all(isinstance(value, str) and value.strip() for value in address.values()):
        return jsonify({"error": "Regal, Fach und Box sind erforderlich."}), 400
    if require_free:
        box = cast(str, address["box"]).strip()
        if not (
            box.isascii()
            and box.isdecimal()
            and len(box) <= 10
            and 1 <= int(box) <= 2_147_483_647
        ):
            return jsonify({"error": "Ungültige vorgeschlagene Boxnummer."}), 400
    try:
        db.session.execute(db.text("BEGIN IMMEDIATE"))
        if "register_variant_name" in payload:
            register_scanner_variant(part_num, payload["register_variant_name"])
        result = update_part_storage(
            part_num, label_format=label_format, require_free=require_free
        )
    except SQLAlchemyError:
        current_app.logger.exception("Scanner storage assignment failed")
        return jsonify({"error": "Unable to update storage"}), 500
    finally:
        db.session.rollback()
    return result


@client_api_bp.put("/parts/<part_num>/storage")
def update_part_storage(
    part_num: str, *, label_format: str | None = None, require_free: bool = False
):
    """Create or update the selected storage location for a catalog part."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    part = db.session.get(RebrickableParts, part_num)
    if part is None:
        return jsonify({"error": "Part not found"}), 404

    color_id = payload.get("color_id")
    if color_id is not None and (
        isinstance(color_id, bool) or not isinstance(color_id, int)
    ):
        return jsonify({"error": "color_id must be an integer or null"}), 400

    fields = ("location", "level", "box", "notes")
    values: dict[str, str | None] = {}
    for field in fields:
        value = payload.get(field, "")
        if not isinstance(value, str) or len(value) > 200:
            return (
                jsonify(
                    {"error": f"{field} must be a string of at most 200 characters"}
                ),
                400,
            )
        values[field] = value.strip() or None

    try:
        storage = legacy_guard(part_num=part_num, color_id=color_id, exact_color=True)
    except Conflict as error:
        return jsonify({"error": error.description, "warehouse_url": "/warehouse"}), 409
    address = {key: values[key] for key in ("location", "level", "box")}
    if require_free and int(address["box"] or "0") in occupied_box_numbers(
        address["location"],
        address["level"],
        exclude_storage_id=storage.id if storage is not None else None,
    ):
        return jsonify({"error": "Boxnummer inzwischen belegt."}), 409
    if storage is None:
        storage = PartStorage(part_num=part_num, color_id=color_id)
        db.session.add(storage)

    for field, value in values.items():
        setattr(storage, field, value)
    if label_format is not None:
        stage_label(address, label_format)
    if not _commit_or_respond():
        return jsonify({"error": "Unable to update storage"}), 500

    return jsonify(
        {
            "id": storage.id,
            "part_num": storage.part_num,
            "color_id": storage.color_id,
            "location": storage.location,
            "level": storage.level,
            "box": storage.box,
            "notes": storage.notes,
        }
    )


def _optional_int(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _commit_or_respond() -> bool:
    """Commit one API write and leave the session usable if persistence fails."""
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Desktop API database write failed")
        return False
    return True

"""Read physical parts boxes using the location API's authentication."""

from flask import Blueprint, jsonify, request
from models import db
from services import part_box_info_service as inventory
from services import shelf_reorganization as shelf
from werkzeug.exceptions import BadRequest

from routes.api_json import payload

part_box_api_bp = Blueprint("part_boxes", __name__, url_prefix="/part-boxes")


def _address(unit_id):
    fields = {"location", "level", "box"} if unit_id is None else set()
    if set(request.args) != fields or any(
        len(values) != 1 for _, values in request.args.lists()
    ):
        raise BadRequest("Supply the exact parts box address")
    if unit_id is None:
        address = request.args.to_dict()
        if any(not value.strip() or len(value) > 200 for value in address.values()):
            raise BadRequest("Invalid legacy address")
        return address
    if not 1 <= unit_id <= 2**63 - 1:
        raise BadRequest("Invalid storage unit ID")
    return {"unit_id": unit_id}


@part_box_api_bp.get("/legacy", defaults={"unit_id": None})
@part_box_api_bp.get("/<int:unit_id>")
def get_part_box_info(unit_id):
    return jsonify(inventory.box_info(_address(unit_id)))


@part_box_api_bp.post("/legacy/reconcile", defaults={"unit_id": None})
@part_box_api_bp.post("/<int:unit_id>/reconcile")
def reconcile_part_box(unit_id):
    return jsonify(
        inventory.reconcile(_address(unit_id), payload("observations")["observations"])
    )


def _shelf_call(action, *fields):
    if request.args:
        raise BadRequest("Unexpected query parameters")
    try:
        return jsonify(action(**payload(*fields)))
    except Exception:
        db.session.rollback()
        raise


@part_box_api_bp.post("/shelf/preview")
def preview_shelf_reorganization():
    return _shelf_call(shelf.preview, "location", "level", "boxes", "queue_labels")


@part_box_api_bp.post("/shelf/photo")
def preview_shelf_photo():
    return _shelf_call(
        shelf.photo_preview, "location", "level", "observations", "complete", "renumber"
    )


@part_box_api_bp.post("/shelf/apply")
def apply_shelf_reorganization():
    return _shelf_call(shelf.apply, "plan_id", "confirmed")


@part_box_api_bp.post("/shelf/labels")
def queue_box_labels():
    return _shelf_call(shelf.queue, "location", "level", "boxes", "confirmed")

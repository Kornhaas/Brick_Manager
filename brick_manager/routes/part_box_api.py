"""Read physical parts boxes using the location API's authentication."""

from flask import Blueprint, jsonify, request
from services import part_box_info_service as inventory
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

"""Narrow API for reviewing and committing physical set-box locations."""

from flask import Blueprint, current_app, jsonify, request
from services import set_location_batch_service as locations
from services import tower_reconciliation_service
from services.set_box_info_service import set_box_info
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import BadRequest

from routes.api_auth import require_bearer_key
from routes.api_json import payload as _payload
from routes.part_box_api import part_box_api_bp

set_location_api_bp = Blueprint(
    "set_location_api", __name__, url_prefix="/api/v1/set-locations"
)
set_location_api_bp.register_blueprint(part_box_api_bp)


@set_location_api_bp.before_request
def require_location_access():
    return require_bearer_key("BRICK_MANAGER_SET_LOCATION_API_KEY", "Set location API")


@set_location_api_bp.errorhandler(locations.LocationBatchError)
def handle_location_error(error):
    return jsonify(
        error=str(error), code=error.code, details=error.details
    ), error.status


@set_location_api_bp.errorhandler(BadRequest)
def handle_bad_request(error):
    return jsonify(error=error.description, code="invalid_request"), 400


@set_location_api_bp.errorhandler(SQLAlchemyError)
def handle_database_error(_error):
    current_app.logger.error("Set location API could not access the collection")
    return jsonify(error="Unable to access set locations", code="database_error"), 503


def _integer_filter(key: str, raw: str) -> int:
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 19:
        raise BadRequest(f"{key} must be a non-negative integer")
    value = int(raw)
    if value > 2**63 - 1:
        raise BadRequest(f"{key} exceeds the supported range")
    return value


@set_location_api_bp.get("")
def list_set_locations():
    supported = {"box_id", "set_num", "tower", "limit", "offset"}
    if any(
        key not in supported or len(values) != 1 for key, values in request.args.lists()
    ):
        raise BadRequest("Unknown or repeated filter")
    return jsonify(
        locations.list_locations(
            box_id=_integer_filter("box_id", request.args["box_id"])
            if "box_id" in request.args
            else None,
            set_num=request.args.get("set_num"),
            tower=_integer_filter("tower", request.args["tower"])
            if "tower" in request.args
            else None,
            limit=_integer_filter("limit", request.args.get("limit", "100")),
            offset=_integer_filter("offset", request.args.get("offset", "0")),
        )
    )


@set_location_api_bp.post("/preview")
def preview_set_locations():
    return jsonify(locations.preview(_payload("changes")["changes"]))


@set_location_api_bp.post("/apply")
def apply_set_locations():
    body = _payload("plan_id", "confirmed")
    return jsonify(locations.apply(body["plan_id"], body["confirmed"]))


@set_location_api_bp.post("/reconcile")
def reconcile_set_tower():
    if request.args:
        raise BadRequest("Unexpected query parameters")
    body = _payload("tower", "observations")
    return jsonify(
        tower_reconciliation_service.reconcile(body["tower"], body["observations"])
    )


@set_location_api_bp.get("/boxes/<int:box_id>")
def get_set_box_info(box_id):
    if request.args:
        raise BadRequest("Unexpected query parameters")
    return jsonify(set_box_info(box_id))

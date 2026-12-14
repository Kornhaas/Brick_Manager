"""Strict JSON objects for inventory API requests."""

from flask import current_app, request
from werkzeug.exceptions import BadRequest


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise BadRequest("Duplicate JSON fields are not allowed")
    return fields


def payload(*fields):
    if not request.is_json:
        raise BadRequest("A JSON object is required")
    try:
        body = current_app.json.loads(
            request.get_data(), object_pairs_hook=_unique_fields
        )
    except (ValueError, RecursionError) as error:
        raise BadRequest("Invalid JSON object") from error
    if not isinstance(body, dict) or set(body) != set(fields):
        raise BadRequest(f"Expected fields: {', '.join(fields)}")
    return body

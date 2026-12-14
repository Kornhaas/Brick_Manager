"""Bearer authentication shared by the versioned API blueprints."""

import hmac

from flask import current_app, jsonify, request


def require_bearer_key(setting: str, api_name: str):
    expected = current_app.config.get(setting, "")
    if not expected:
        return jsonify(error=f"{api_name} is not configured"), 503
    if current_app.config.get(
        "BRICK_MANAGER_SET_LOCATION_API_KEY"
    ) == current_app.config.get("BRICK_MANAGER_CLIENT_API_KEY"):
        return jsonify(error="Desktop and set location API keys must be distinct"), 503
    scheme, _, supplied = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not supplied:
        return jsonify(error="Authentication required"), 401
    if not hmac.compare_digest(supplied.encode(), expected.encode()):
        return jsonify(error="Invalid credentials"), 401
    return None

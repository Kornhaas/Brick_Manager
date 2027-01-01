"""Resolve BrickLink numbers for the desktop catalog lookup."""

import re

import requests

from services.rebrickable_service import RebrickableService

_LEGACY_PLACEHOLDER = (
    "test-token"  # Earlier deployments used this instead of an API key.
)
# https://www.bricklink.com/v2/catalog/catalogitem.page?P=18929c02
_OFFLINE_ALIASES = {"18929c02": "65096"}


class LookupUnavailable(Exception):
    """The remote catalog could not answer the lookup."""


def resolve_bricklink(number: str, token: str | None) -> str | None:
    """Accept only a unique match that explicitly lists this BrickLink ID."""
    if number in _OFFLINE_ALIASES:
        return _OFFLINE_ALIASES[number]
    if (
        not token
        or token == _LEGACY_PLACEHOLDER
        or not re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", number)
    ):
        return None

    try:
        response = requests.get(
            RebrickableService.BASE_URL + "parts/",
            params={"bricklink_id": number, "inc_part_details": 1, "page_size": 2},
            headers={"Authorization": f"key {token}", "Accept": "application/json"},
            timeout=3,
            allow_redirects=False,
        )
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise LookupUnavailable
        data = response.json()
    except (requests.RequestException, ValueError):
        raise LookupUnavailable from None

    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise LookupUnavailable
    rows = data["results"]
    if data.get("count") != 1 or data.get("next") is not None or len(rows) != 1:
        return None
    row = rows[0]
    if not isinstance(row, dict) or not isinstance(row.get("external_ids"), dict):
        raise LookupUnavailable
    ids = row["external_ids"].get("BrickLink")
    target = row.get("part_num")
    if isinstance(ids, list) and number in ids and isinstance(target, str):
        return target
    return None

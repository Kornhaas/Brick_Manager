# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=1.30,<2", "httpx>=0.28,<1", "pydantic>=2.10,<3"]
# ///
"""Codex stdio adapter for the Brick Manager set-box location API."""

import json
import os
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlsplit

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, StrictBool

server = FastMCP("Brick Manager Set-Lagerplätze")
Coordinate = Annotated[int, Field(strict=True, ge=1, le=1000)]
BoxId = Annotated[int, Field(strict=True, gt=0)]


class LocationChange(BaseModel):
    """Zielplatz einer physischen Setbox. Position 1 ist ganz unten."""

    model_config = ConfigDict(extra="forbid")
    box_id: BoxId
    tower: Coordinate
    position: Coordinate
    set_num: str | None = None


def api_origin() -> str:
    value = os.getenv("BRICK_MANAGER_URL", "").strip().rstrip("/")
    try:
        url = urlsplit(value)
        if (
            url.scheme in {"http", "https"}
            and url.hostname
            and url.username is None
            and url.password is None
            and not (url.path or url.query or url.fragment)
            and (url.port is None or url.port > 0)
        ):
            return value
    except ValueError:
        pass
    raise ValueError(
        "BRICK_MANAGER_URL muss die HTTP(S)-Adresse des Servers enthalten."
    )


def api_key() -> str:
    token = os.getenv("BRICK_MANAGER_SET_LOCATION_API_KEY", "").strip()
    filename = os.getenv("BRICK_MANAGER_SET_LOCATION_KEY_FILE")
    if not token and filename:
        try:
            token = Path(filename).read_text(encoding="utf-8-sig").strip()
        except (OSError, UnicodeError):
            raise ValueError(
                "Datei für den Lagerplatz-API-Schlüssel nicht lesbar."
            ) from None
    if not token or not token.isascii() or not all(33 <= ord(c) <= 126 for c in token):
        raise ValueError("Lagerplatz-API-Schlüssel fehlt oder ist ungültig.")
    return token


def request_api(
    method: str,
    suffix: str = "",
    *,
    params: dict | None = None,
    payload: dict | None = None,
) -> CallToolResult:
    url = api_origin() + "/api/v1/set-locations" + suffix
    key = api_key()
    try:
        with httpx.Client(
            timeout=20, trust_env=False, follow_redirects=False
        ) as client:
            response = client.request(
                method,
                url,
                params=params,
                json=payload,
                headers={"Authorization": f"Bearer {key}"},
            )
    except httpx.HTTPError:
        raise ValueError("Brick Manager konnte nicht erreicht werden.") from None
    try:
        data = response.json()
    except ValueError:
        data = None
    if not response.is_success:
        data = error_details(data, response.status_code, key)
    if not isinstance(data, dict):
        raise ValueError("Die Serverantwort enthält kein JSON-Objekt.")
    return CallToolResult(
        isError=not response.is_success,
        content=[TextContent(type="text", text=json.dumps(data, ensure_ascii=False))],
        structuredContent=data,
    )


def error_details(data: Any, status: int, key: str) -> dict[str, Any]:
    """Keep the API's error contract and discard unrelated upstream fields."""
    data = data if isinstance(data, dict) else {}
    error = data.get("error")
    result: dict[str, Any] = {
        "status": status,
        "error": error.replace(key, "[geschützt]")[:600]
        if isinstance(error, str)
        else "Anfrage fehlgeschlagen.",
    }
    if isinstance(data.get("code"), str):
        result["code"] = data["code"].replace(key, "[geschützt]")[:80]
    details = data.get("details")
    if isinstance(details, dict):
        safe = {
            k: details[k]
            for k in ("box_id", "tower", "position")
            if type(details.get(k)) is int
        }
        if isinstance(details.get("box_ids"), list):
            safe["box_ids"] = [v for v in details["box_ids"] if type(v) is int]
        if isinstance(details.get("field"), str):
            safe["field"] = details["field"].replace(key, "[geschützt]")[:80]
        result["details"] = safe
    return result


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def list_set_locations(
    box_id: BoxId | None = None,
    set_num: str | None = None,
    tower: Coordinate | None = None,
    limit: Annotated[int, Field(ge=1, le=500)] = 100,
    offset: Annotated[int, Field(ge=0)] = 0,
) -> CallToolResult:
    """Liest Boxnummer, Setnummer und Platz. Für Folgeseiten next_offset verwenden."""
    filters = {
        "box_id": box_id,
        "set_num": set_num,
        "tower": tower,
        "limit": limit,
        "offset": offset,
    }
    return request_api(
        "GET", params={k: v for k, v in filters.items() if v is not None}
    )


@server.tool(annotations=ToolAnnotations(destructiveHint=False, openWorldHint=False))
def preview_set_locations(
    changes: Annotated[list[LocationChange], Field(min_length=1, max_length=500)],
) -> CallToolResult:
    """Erstellt einen Plan. Zeige Boxnummern sowie alte und neue Plätze vor der Bestätigung."""
    return request_api(
        "POST",
        "/preview",
        payload={"changes": [c.model_dump(exclude_none=True) for c in changes]},
    )


@server.tool(
    annotations=ToolAnnotations(
        destructiveHint=True, idempotentHint=True, openWorldHint=False
    )
)
def apply_set_locations(plan_id: str, confirmed: StrictBool) -> CallToolResult:
    """Übernimmt genau den angezeigten Plan nach ausdrücklicher Bestätigung durch den Benutzer."""
    if not confirmed:
        raise ValueError("Der angezeigte Plan muss zuerst bestätigt werden.")
    return request_api(
        "POST", "/apply", payload={"plan_id": plan_id, "confirmed": True}
    )


if __name__ == "__main__":
    server.run(transport="stdio")

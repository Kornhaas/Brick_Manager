# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=1.30,<2", "httpx>=0.28,<1", "pydantic>=2.10,<3"]
# ///
"""Codex stdio adapter for the Brick Manager box inventory and location API."""

import json
import os
from pathlib import Path
from typing import Annotated, Any, Literal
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


class SetBoxObservation(BaseModel):
    """Gelesenes Etikett an einer Position. Unlesbare Kennungen weglassen."""

    model_config = ConfigDict(extra="forbid")
    position: Coordinate
    box_id: BoxId | None = None
    set_num: str | None = None


class PartObservation(BaseModel):
    """Gezählte Stückzahl eines Teils in genau einer Farbe."""

    model_config = ConfigDict(extra="forbid")
    part_num: Annotated[str, Field(min_length=1)]
    color_id: Annotated[int, Field(strict=True)] | None
    quantity: Annotated[int, Field(strict=True, ge=0, le=2147483647)]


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


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def reconcile_set_tower(
    tower: Coordinate,
    observations: Annotated[list[SetBoxObservation], Field(max_length=500)],
) -> CallToolResult:
    """Vergleicht gelesene Etiketten mit dem Turm. Position 1 ist unten.

    Für eine Belegungsprüfung ohne Etiketten eine leere Liste übergeben.
    Mehrere Boxen auf einem Platz einzeln melden. Mehrdeutige Treffer
    und Konflikte mit den betroffenen Boxnummern ausgeben.
    """
    return request_api(
        "POST",
        "/reconcile",
        payload={
            "tower": tower,
            "observations": [obs.model_dump(exclude_none=True) for obs in observations],
        },
    )


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def get_set_box_info(box_id: BoxId) -> CallToolResult:
    """Liest Lagerplatz, Setstatus und die fehlenden Haupt- und Ersatzteile einer Setbox."""
    return request_api("GET", f"/boxes/{box_id}")


def part_box_address(
    unit_id: int | None, location: str | None, level: str | None, box: str | None
) -> tuple[str, dict | None]:
    fields = {"location": location, "level": level, "box": box}
    if unit_id is not None and all(value is None for value in fields.values()):
        return f"/part-boxes/{unit_id}", None
    if unit_id is None and all(value and value.strip() for value in fields.values()):
        return "/part-boxes/legacy", fields
    raise ValueError("Bitte entweder unit_id oder location, level und box angeben.")


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def get_part_box_info(
    unit_id: BoxId | None = None,
    location: str | None = None,
    level: str | None = None,
    box: str | None = None,
) -> CallToolResult:
    """Liest Teile, Farben und Mengen einer Teilebox per Lager-ID oder Standort, Ebene und Box."""
    suffix, params = part_box_address(unit_id, location, level, box)
    return request_api("GET", suffix, params=params)


@server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def reconcile_part_box(
    observations: Annotated[list[PartObservation], Field(max_length=500)],
    unit_id: BoxId | None = None,
    location: str | None = None,
    level: str | None = None,
    box: str | None = None,
) -> CallToolResult:
    """Vergleicht gezählte Teile je Farbe mit dem Bestand einer Teilebox.

    Adresse per Lager-ID oder Standort, Ebene und Box angeben. Bei unbekannter
    Farbe color_id auf null setzen. Nur tatsächlich gezählte Mengen melden.
    """
    suffix, params = part_box_address(unit_id, location, level, box)
    return request_api(
        "POST",
        suffix + "/reconcile",
        params=params,
        payload={"observations": [obs.model_dump() for obs in observations]},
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


PartNumbers = str | Annotated[list[str], Field(min_length=1, max_length=500)]


class PhotoBox(BaseModel):
    """Sichere Zielbox und Teilenummer getrennt vom gelesenen Aufdruck. Unklar = null."""

    model_config = ConfigDict(extra="forbid")
    box: str | None
    part_num: PartNumbers | None
    label_box: str | None
    label_part: PartNumbers | None
    condition: Literal[
        "good", "handwritten", "damaged", "missing", "incorrect", "illegible", "unknown"
    ]
    size: Literal["small", "large", "unknown"]


@server.tool(annotations=ToolAnnotations(destructiveHint=False, openWorldHint=False))
def preview_shelf_photo(
    location: str,
    level: str,
    observations: Annotated[list[PhotoBox], Field(min_length=1, max_length=500)],
    complete: StrictBool,
    renumber: StrictBool = False,
) -> CallToolResult:
    """Fotos je Fach abgleichen. Links unten beginnen, stapelweise nach oben, dann rechts.
    Für blaue Sichtlagerboxen auch bei großer Front immer kleine Etiketten wählen.
    Bei Schubladen vorhandene Nummern behalten.
    Pro Box eine Beobachtung. Mehrere Nummern als Liste in part_num (Inhalt)
    und label_part (Aufdruck) angeben. Unvollständige Zuordnung als null melden.
    Sichtbare Etiketten auf Handschrift, Schäden, falsche Angaben und Lesbarkeit prüfen.
    Größe aus Boxfront und Vergleichsboxen schätzen, im Zweifel unknown. Keine Inhalte raten.
    Bei verdeckten Boxen oder Ausschnitten complete=false. Nur auf Wunsch neu nummerieren.
    Bei Konflikten mit dem Bestand nachfragen. Alle Änderungen, Auslagerungen und Nachdrucke
    vor apply_shelf_reorganization zeigen und ausdrückliche Bestätigung abwarten.
    """
    return request_api(
        "POST",
        "/part-boxes/shelf/photo",
        payload=dict(
            location=location,
            level=level,
            observations=[o.model_dump() for o in observations],
            complete=complete,
            renumber=renumber,
        ),
    )


class ShelfBox(BaseModel):
    model_config = ConfigDict(extra="forbid")
    box: str
    part_num: PartNumbers


@server.tool(annotations=ToolAnnotations(destructiveHint=False, openWorldHint=False))
def preview_shelf_reorganization(
    location: str,
    level: str,
    boxes: Annotated[list[ShelfBox], Field(min_length=1, max_length=500)],
    queue_labels: StrictBool = False,
) -> CallToolResult:
    """Vollständiges Fach ohne Lager-IDs aus Foto prüfen. Nur sichere Box- und Teilenummern,
    jede Box einmal, mehrere Teilenummern derselben Box als Liste in part_num angeben,
    keine Mengen raten. Bei Lücken nachfragen. Alle Änderungen zeigen, insbesondere
    after=null (Adresse entfällt) und entfernte Druckaufträge. Optional kleine Etiketten.
    """
    return request_api(
        "POST",
        "/part-boxes/shelf/preview",
        payload=dict(
            location=location,
            level=level,
            boxes=[box.model_dump() for box in boxes],
            queue_labels=queue_labels,
        ),
    )


@server.tool(
    annotations=ToolAnnotations(
        destructiveHint=True, idempotentHint=True, openWorldHint=False
    )
)
def apply_shelf_reorganization(plan_id: str, confirmed: StrictBool) -> CallToolResult:
    """Nur nach ausdrücklicher Bestätigung des vollständigen Fachplans übernehmen."""
    if not confirmed:
        raise ValueError("Vorschau zuerst bestätigen.")
    return request_api(
        "POST", "/part-boxes/shelf/apply", payload=dict(plan_id=plan_id, confirmed=True)
    )


@server.tool(annotations=ToolAnnotations(destructiveHint=False, openWorldHint=False))
def queue_box_labels(
    location: str,
    level: str,
    boxes: Annotated[list[str], Field(min_length=1, max_length=500)],
    confirmed: StrictBool,
) -> CallToolResult:
    """Nach Bestätigung kleine Etiketten für bestehende Boxnummern eines Fachs vormerken."""
    if not confirmed:
        raise ValueError("Druckvormerkung zuerst bestätigen.")
    return request_api(
        "POST",
        "/part-boxes/shelf/labels",
        payload=dict(location=location, level=level, boxes=boxes, confirmed=True),
    )


if __name__ == "__main__":
    server.run(transport="stdio")

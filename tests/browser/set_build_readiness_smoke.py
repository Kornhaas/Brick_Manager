"""Build percentages, spare indicators and set-box locations in isolated Edge."""

import os
import sys
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "brick_manager")]

from models import db  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from brick_manager.tests.conftest import create_test_app  # noqa: E402
from brick_manager.tests.test_model_completion import buildable  # noqa: E402


def main():
    app = create_test_app()
    with app.app_context():
        db.create_all()
        first, _second, _spare_id = buildable.__wrapped__()
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    errors = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=os.environ.get("BRICK_BROWSER_CHANNEL"), headless=True
            )
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route(
                "**/*",
                lambda route: (
                    route.continue_()
                    if route.request.url.startswith(origin)
                    else route.abort()
                ),
            )
            for width in (1440, 390):
                page.set_viewport_size({"width": width, "height": 950})
                page.goto(origin + "/set_maintain?box_id=1&completion=complete")
                expect(page.locator("#set-box-1")).to_contain_text("7/7")
                expect(page.locator("#set-box-1 .set-spare-progress")).to_contain_text(
                    "0.0 %"
                )
                page.locator("#set-box-1 .set-detail-link").click()
                expect(page.locator("#detail-progress")).to_have_text("100 %")
                location = page.locator("#detail-storage-tower")
                location.select_option("1")
                page.locator("#detail-storage-position").select_option("3")
                spare = page.locator(f'[name="part_id_{first.spare}"]')
                spare.fill("1")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                expect(location).to_have_value("1")
                expect(page.locator("#detail-progress")).to_have_text("100 %")
                expect(page.locator("#detail-spare-progress")).to_have_text(
                    "Ersatzteile: 33,33 %"
                )
                page.reload()
                expect(location).to_have_value("1")
                page.goto(origin + "/set_maintain?q=Turm%2001")
                expect(page.locator(".set-row")).to_have_count(1)
                expect(page.locator("#set-box-1 .set-storage-location")).to_have_text(
                    "Turm 01 / Position 03 von unten"
                )
                page.goto(origin + "/missing_parts?box_id=1")
                expect(page.locator('[data-part-role="model"]')).to_have_count(0)
                expect(page.locator('[data-part-role="spare"]')).to_have_count(1)
                expect(
                    page.get_by_text("Nur Ersatzteile fehlen in dieser Auswahl.")
                ).to_be_visible()
                expect(
                    page.get_by_text("Setbox: Turm 01 / Position 03 von unten")
                ).to_be_visible()
                page.goto(origin + first.path)
                page.locator(f'[name="part_id_{first.regular}"]').fill("4")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-progress")).to_have_text("85,71 %")
                expect(page.locator("#detail-spare-progress")).to_have_text(
                    "Ersatzteile: 33,33 %"
                )
                page.goto(origin + "/missing_parts?box_id=1")
                expect(
                    page.locator('[data-part-role="model"] .part-role')
                ).to_have_text("Modellteil")
                expect(
                    page.locator('[data-part-role="spare"] .part-role')
                ).to_have_text("Ersatzteil")
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                page.goto(origin + first.path)
                page.locator(f'[name="part_id_{first.regular}"]').fill("5")
                spare.fill("0")
                location.select_option("")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                expect(page.locator("#detail-progress")).to_have_text("100 %")
                expect(page.locator("#detail-spare-progress")).to_have_text(
                    "Ersatzteile: 0 %"
                )
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                print(
                    f"PASS: build readiness, spare edits, box-location save/search/clear at {width}px"
                )
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        with app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()


if __name__ == "__main__":
    main()

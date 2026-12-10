"""Bottom-numbered native dropdowns, paired saves, retry and plain forms."""

import os
import sys
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "brick_manager")]

from models import User_Set, db  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from brick_manager.tests.conftest import create_test_app  # noqa: E402
from brick_manager.tests.test_set_detail import seed_set_copies  # noqa: E402


def main():
    app = create_test_app()
    with app.app_context():
        db.create_all()
        first, second = seed_set_copies()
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
            for width in (1440, 390):
                with app.app_context():
                    db.session.get(
                        User_Set, first.id
                    ).storage_location = "Turm 28 / Position 01 von unten"
                    db.session.get(User_Set, second.id).storage_location = "Regal <Alt>"
                    db.session.commit()
                context = browser.new_context(viewport={"width": width, "height": 950})
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.route(
                    "**/*",
                    lambda route: (
                        route.continue_()
                        if route.request.url.startswith(origin)
                        else route.abort()
                    ),
                )
                page.goto(origin + first.path)
                tower = page.get_by_label("Turm", exact=True)
                position = page.get_by_label("Position · von unten", exact=True)
                expect(tower).to_have_value("28")
                expect(position).to_have_value("1")
                payloads = []
                page.on(
                    "request",
                    lambda request, payloads=payloads: (
                        payloads.append(request.post_data_json)
                        if request.method == "POST"
                        else None
                    ),
                )
                position.select_option("2")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                assert (
                    payloads[-1]["storage_tower"] == "28"
                    and payloads[-1]["storage_position"] == "2"
                )
                tower.select_option("")
                expect(position).to_have_value("")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                tower.select_option("2")
                page.locator("#save-detail").click()
                expect(page.locator("#error-storage_position")).to_be_visible()
                position.select_option("3")
                page.route("**/details", lambda route: route.abort(), times=1)
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_contain_text(
                    "Speichern fehlgeschlagen"
                )
                expect(tower).to_have_value("2")
                expect(position).to_have_value("3")
                page.locator("#retry-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                page.reload()
                expect(tower).to_have_value("2")
                expect(position).to_have_value("3")
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                with app.app_context():
                    assert (
                        db.session.get(User_Set, first.id).storage_location
                        == "Turm 02 / Position 03 von unten"
                    )
                    assert (
                        db.session.get(User_Set, second.id).storage_location
                        == "Regal <Alt>"
                    )
                context.close()
                print(
                    f"PASS {width}px: dropdowns, paired position-only save, clear, validation, retry, reload"
                )
            context = browser.new_context(
                java_script_enabled=False, viewport={"width": 390, "height": 950}
            )
            page = context.new_page()
            page.goto(origin + second.path)
            expect(
                page.get_by_text("Bisheriger Lagerplatz: Regal <Alt>.", exact=False)
            ).to_be_visible()
            page.locator("#save-detail").click()
            expect(page.locator("#detail-storage-tower")).to_have_value("legacy")
            page.locator("#detail-storage-tower").select_option("3")
            page.locator("#detail-storage-position").select_option("1")
            page.locator("#save-detail").click()
            expect(page.locator("#detail-storage-tower")).to_have_value("3")
            expect(page.locator("#detail-storage-position")).to_have_value("1")
            context.close()
            print(
                "PASS 390px without JavaScript: preserve legacy location, replace via plain form"
            )
            assert errors == [], errors
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=5)
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    main()

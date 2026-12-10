"""Sealed legacy counts, filtering and status changes in an isolated collection."""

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
from brick_manager.tests.test_missing_parts_filter import seed_missing_boxes  # noqa: E402


def main():
    app = create_test_app()
    with app.app_context():
        db.create_all()
        seed_missing_boxes()
        db.session.get(User_Set, 389).status = "sealed"
        db.session.commit()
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
                page.set_viewport_size({"width": width, "height": 900})
                page.goto(origin + "/missing_parts?box_id=389")
                expect(page.locator(".missing-row")).to_have_count(0)
                page.goto(origin + "/set_maintain?box_id=389&completion=complete")
                expect(page.locator("#set-box-389")).to_contain_text("4/4")
                page.locator("#set-box-389 .set-detail-link").click()
                note = page.locator("#sealed-inventory-note")
                expect(note).to_be_visible()
                expect(page.locator("#detail-progress")).to_have_text("100 %")
                quantities = page.locator("[data-required]")
                assert quantities.count() == 3
                assert quantities.evaluate_all(
                    "items => items.every(item => item.value === '0')"
                )
                expect(
                    page.locator('[data-part-row][data-quantity-state="complete"]')
                ).to_have_count(3)
                page.locator("#filter-mismatched-parts").check()
                expect(page.locator("[data-part-row]:visible")).to_have_count(0)
                page.locator("#filter-mismatched-parts").uncheck()
                page.locator("#detail-status").select_option("unknown")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                expect(note).to_be_hidden()
                expect(page.locator("#detail-progress")).to_have_text("0 %")
                expect(
                    page.locator('[data-part-row][data-quantity-state="missing"]')
                ).to_have_count(3)
                page.goto(origin + "/missing_parts?box_id=389")
                expect(page.locator(".missing-row")).to_have_count(3)
                page.goto(origin + "/set_maintain/389/details")
                page.locator("#detail-status").select_option("sealed")
                page.locator("#save-detail").click()
                expect(page.locator("#detail-save-state")).to_have_text(
                    "Alle Änderungen gespeichert"
                )
                expect(note).to_be_visible()
                expect(page.locator("#detail-progress")).to_have_text("100 %")
                assert quantities.evaluate_all(
                    "items => items.every(item => item.value === '0')"
                )
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                print(
                    f"PASS: sealed Box 389, counts, filters, status changes at {width}px"
                )
            assert not errors, errors
            browser.close()
        with app.app_context():
            copy = db.session.get(User_Set, 389)
            assert copy.status == "sealed"
            assert all(row.have_quantity == 0 for row in copy.parts_in_set)
            assert all(row.have_quantity == 0 for row in copy.user_minifigure_parts)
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

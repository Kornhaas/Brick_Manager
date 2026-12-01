"""Real GET form and AJAX filter checks using an isolated synthetic collection."""

import os
import sys
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "brick_manager")]

from models import db  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from brick_manager.tests.conftest import create_test_app  # noqa: E402
from brick_manager.tests.test_missing_parts_filter import seed_missing_boxes  # noqa: E402


def hold_requests(routes):
    def hold(route):
        routes.append(route)

    return hold


def main():
    app = create_test_app()
    with app.app_context():
        db.create_all()
        seed_missing_boxes()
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
            # No external services or vendor assets are needed for filter behavior.
            page.route(
                "**/*",
                lambda route: (
                    route.continue_()
                    if route.request.url.startswith(origin)
                    else route.abort()
                ),
            )
            for width in (1440, 390):
                page.set_viewport_size({"width": width, "height": 1000})
                page.goto(origin + "/set_maintain")
                field = page.locator("#box-id-filter")
                field.fill("390-401;402")
                page.locator("#group-filter").select_option("theme")
                field.press("Enter")
                expect(page.locator(".set-row")).to_have_count(4)
                expect(page.locator(".theme-group-row")).to_have_count(1)
                page.locator("#set-box-390 .set-detail-link").click()
                page.locator("#set-back-link").click()
                expect(field).to_have_value("390-401;402")
                expect(page.locator(".set-row")).to_have_count(4)

                page.goto(origin + "/missing_parts?box_id=390-401&group=box")
                expect(page.locator("h1")).to_have_text("Fehlteile")
                expect(
                    page.locator('.dropdown-item[href="/missing_parts"]')
                ).to_have_text("Fehlteile")
                expect(page.locator("[data-collection-filters]")).to_have_count(1)
                field = page.locator("#set_filter_input")
                expect(field).to_have_value("390-401")
                rows = page.locator(".missing-row")
                expect(rows).to_have_count(9)
                assert set(
                    rows.evaluate_all("rows => rows.map(row => row.dataset.boxId)")
                ) == {"390", "395", "401"}
                expect(page.locator(".missing-group")).to_have_count(3)
                page.locator('[data-group-action="close"]').click()
                expect(page.locator(".missing-group[open]")).to_have_count(0)
                page.locator(".missing-group summary").first.click()
                expect(page.locator(".missing-group[open]")).to_have_count(1)
                page.locator('[data-group-action="open"]').click()
                expect(page.locator(".missing-group[open]")).to_have_count(3)
                page.locator("#spare-filter").uncheck()
                page.locator("#set-filter-form button[type=submit]").click()
                expect(rows).to_have_count(6)
                expect(page.locator("#spare-filter")).not_to_be_checked()
                # Direct grouping links apply the current filter draft, reset the
                # page and retain the selection after a reload and browser Back.
                page.locator('[data-missing-group="color"]').click()
                expect(page.locator('[data-missing-group="color"]')).to_have_attribute(
                    "aria-current", "true"
                )
                expect(page.locator("#group-filter")).to_have_value("color")
                expect(field).to_have_value("390-401")
                expect(page.locator("#spare-filter")).not_to_be_checked()
                expect(page.locator(".missing-group summary")).to_contain_text(["Red"])
                page.reload()
                expect(page.locator('[data-missing-group="color"]')).to_have_attribute(
                    "aria-current", "true"
                )
                page.locator('[data-missing-group="category"]').focus()
                page.keyboard.press("Enter")
                expect(page.locator(".missing-group summary")).to_contain_text(
                    ["Bricks"]
                )
                page.go_back()
                expect(page.locator("#group-filter")).to_have_value("color")
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                # Actual typed minifigure save, retry and independent regular identity.
                amount = page.locator(
                    '.missing-row[data-box-id="390"] input[data-part-type="minifig"]'
                )
                regular = page.locator(
                    '.missing-row[data-box-id="390"] input[data-part-type="regular"]'
                )
                original_regular = regular.input_value()
                held = []
                page.route(
                    "**/update_quantity",
                    hold_requests(held),
                    times=1,
                )
                amount.fill("1")
                expect(page.locator("#feedback")).to_have_attribute(
                    "data-state", "saving"
                )
                before_grouping = page.url
                page.locator('[data-missing-group="category"]').click()
                assert page.url == before_grouping
                expect(amount).to_have_value("1")
                held[0].fulfill(status=503, json={"error": "temporarily unavailable"})
                expect(page.locator("#feedback")).to_have_attribute(
                    "data-state", "error"
                )
                before_grouping = page.url
                page.locator('[data-missing-group="category"]').click()
                assert page.url == before_grouping
                expect(amount).to_have_value("1")
                expect(page.locator("#quantity-status")).to_contain_text(
                    "offene Mengenänderungen"
                )
                page.locator("#quantity-retry").click()
                expect(page.locator("#feedback")).to_have_attribute(
                    "data-state", "saved"
                )
                expect(amount).to_have_attribute("data-original", "1")
                expect(regular).to_have_value(original_regular)
                amount.fill("0")
                expect(page.locator("#feedback")).to_have_attribute(
                    "data-state", "saved"
                )
                expect(amount).to_have_attribute("data-original", "0")
                # Grouping uses unsent filter controls, while failed/invalid
                # quantity edits block navigation through the same form guard.
                amount.fill("")
                expect(page.locator("#feedback")).to_have_attribute(
                    "data-state", "invalid"
                )
                page.locator('[data-missing-group="category"]').click()
                assert page.url == before_grouping
                expect(amount).to_have_value("")
                amount.fill("0")
                expect(page.locator("#feedback")).to_have_attribute(
                    "data-state", "saved"
                )
                expect(amount).to_have_attribute("data-original", "0")
                field.fill("390;401")
                page.locator('[data-missing-group="color"]').click()
                expect(rows).to_have_count(4)
                assert parse_qs(urlsplit(page.url).query)["box_id"] == ["390;401"]
                expect(page.locator("#group-filter")).to_have_value("color")
                field.fill("390–401")
                field.press("Enter")
                expect(field).to_have_value("390–401")
                expect(rows).to_have_count(6)
                field.fill("999-1001")
                field.press("Enter")
                expect(
                    page.get_by_role("heading", name="Keine Fehlteile gefunden")
                ).to_be_visible()
                expect(field).to_have_value("999-1001")
                field.fill("wrong")
                field.press("Enter")
                expect(page.get_by_role("alert")).to_contain_text(
                    "Boxnummernfilter ist ungültig"
                )
                expect(field).to_have_value("wrong")
                field.fill("390-401")
                field.press("Enter")
                expect(rows).to_have_count(6)
                page.locator("#clear-filters").click()
                expect(field).to_have_value("")
                expect(rows).to_have_count(18)
            fallback = browser.new_page(java_script_enabled=False)
            fallback.route(
                "**/*",
                lambda route: (
                    route.continue_()
                    if route.request.url.startswith(origin)
                    else route.abort()
                ),
            )
            fallback.goto(
                origin
                + "/missing_parts?box_id=389;390&group=category&include_spare=false"
            )
            fallback.locator('[data-missing-group="color"]').click()
            expect(fallback.locator('[data-missing-group="color"]')).to_have_attribute(
                "aria-current", "true"
            )
            expect(fallback.locator(".missing-group summary")).to_contain_text(["Red"])
            expect(fallback.locator(".missing-row")).to_have_count(4)
            expect(fallback.locator("#set_filter_input")).to_have_value("389;390")
            fallback.close()
            assert not errors, errors
            browser.close()
            print(
                "PASS: shared desktop/mobile filters, grouping switches/history/drafts and quantity guard, multibox return, typed saves/retry, spare filter, Enter, invalid/empty recovery and reset"
            )
    finally:
        server.shutdown()
        thread.join(timeout=5)
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    main()

"""Real GET form and AJAX filter checks using an isolated synthetic collection."""

import os
import re
import sys
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "brick_manager")]

from models import db  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from brick_manager.tests.conftest import create_test_app  # noqa: E402
from brick_manager.tests.test_missing_parts_filter import seed_missing_boxes  # noqa: E402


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
                page.goto(origin + "/missing_parts")
                expect(
                    page.locator('.dropdown-item[href="/missing_parts"]')
                ).to_have_text(page.locator("h1").inner_text())
                field = page.locator("#set_filter_input")
                field.fill("390-401")
                page.locator('#set-filter-form button[type="submit"]').click()
                expect(page).to_have_url(re.compile(r"set_filter=390-401"))
                expect(field).to_have_value("390-401")
                expect(page.locator(".text-info").first).to_have_text("3/6")
                page.locator('label[for="listViewBtn"]').click()
                rows = page.locator("#all-parts-table-body tr")
                expect(rows).to_have_count(9)
                assert set(rows.locator("td:nth-child(4)").all_text_contents()) == {
                    "390",
                    "395",
                    "401",
                }
                expect(
                    rows.locator('input[data-part-type="Minifigure Part"]')
                ).to_have_count(3)
                page.locator('label[for="categoryViewBtn"]').click()
                page.locator("#global-toggle-spare-parts").uncheck()
                expect(page.locator("#category-grid .bg-primary")).to_have_text(
                    re.compile(r"^6 ")
                )
                expect(page.locator("#category-grid .bg-warning")).to_have_text(
                    re.compile(r"^12 ")
                )
                page.locator("#category-grid .category-card").click()
                expect(page.locator("#parts-table-body tr")).to_have_count(6)
                assert set(
                    page.locator("#parts-table-body input[data-set-id]").evaluate_all(
                        "inputs => inputs.map(input => input.dataset.setId)"
                    )
                ) == {"390", "395", "401"}
                # Keyboard submission also accepts typographic range separators.
                field.fill("390–401")
                field.press("Enter")
                expect(field).to_have_value("390–401")
                expect(page.locator(".text-info").first).to_have_text("3/6")
                field.fill("999-1001")
                field.press("Enter")
                expect(page.locator(".alert-warning h4")).to_be_visible()
                expect(page.locator("#category-grid")).to_have_count(0)
                recovery = page.locator("#new_set_filter")
                recovery.fill("wrong")
                recovery.press("Enter")
                expect(page.get_by_role("alert")).to_contain_text(
                    "Boxnummernfilter ist ungültig"
                )
                expect(recovery).to_have_value("wrong")
                recovery.fill("390-401")
                recovery.press("Enter")
                expect(page.locator("#set_filter_input")).to_have_value("390-401")
                page.locator('#set-filter-form button[type="button"]').click()
                expect(page.locator("#set_filter_input")).to_have_value("")
                page.locator('label[for="listViewBtn"]').click()
                expect(rows).to_have_count(18)
            assert not errors, errors
            browser.close()
            print(
                "PASS: desktop/mobile box range, category/list/minifigures, spare toggle, Enter, empty/invalid recovery and reset"
            )
    finally:
        server.shutdown()
        thread.join(timeout=5)
        with app.app_context():
            db.session.remove()
            db.engine.dispose()


if __name__ == "__main__":
    main()

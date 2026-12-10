"""Counted spares can be reassigned from desktop or mobile without JavaScript."""

import os
import sys
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "brick_manager")]

from models import User_Parts, db  # noqa: E402
from playwright.sync_api import expect, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from brick_manager.tests.conftest import create_test_app  # noqa: E402
from brick_manager.tests.test_set_detail import seed_set_copies  # noqa: E402


def main():
    app = create_test_app()
    app.config["WTF_CSRF_ENABLED"] = True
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
                    model = db.session.get(User_Parts, first.regular)
                    model.quantity, model.have_quantity = 4, 3
                    spare = db.session.get(User_Parts, first.spare)
                    spare.part_num, spare.have_quantity = model.part_num, 1
                    db.session.commit()
                context = browser.new_context(
                    java_script_enabled=width != 390,
                    viewport={"width": width, "height": 950},
                )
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
                page.goto(origin + "/set_maintain?box_id=1&per_page=25")
                summary = page.locator("#reconcile-spares summary")
                summary.focus()
                page.keyboard.press("Enter")
                expect(page.locator("#reconcile-spares p")).to_contain_text("Für 1 Set")
                expect(
                    page.locator('#reconcile-spares input[name="csrf_token"]')
                ).not_to_have_value("")
                page.get_by_role("button", name="Gezählte Ersatzteile umtragen").click()
                expect(page.locator(".alert-success")).to_contain_text(
                    "1 gezähltes Ersatzteil in 1 Set"
                )
                assert "box_id=1" in page.url and "per_page=25" in page.url
                with app.app_context():
                    assert db.session.get(User_Parts, first.regular).have_quantity == 4
                    assert db.session.get(User_Parts, first.spare).have_quantity == 0
                    assert db.session.get(User_Parts, second.regular).have_quantity == 4
                    assert db.session.get(User_Parts, second.spare).have_quantity == 1
                page.locator("#reconcile-spares summary").click()
                page.get_by_role("button", name="Gezählte Ersatzteile umtragen").click()
                expect(page.locator(".alert-success")).to_contain_text(
                    "0 gezählte Ersatzteile"
                )
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= window.innerWidth"
                )
                print(
                    f"PASS {width}px, JavaScript={width != 390}: keyboard, CSRF, scoped transfer, repeat, no overflow"
                )
                context.close()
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

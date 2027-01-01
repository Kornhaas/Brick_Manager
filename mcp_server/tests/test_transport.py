"""Round trip over stdio into a local HTTP double. Run with Python unittest."""

import json
import os
import queue
import shutil
import subprocess  # nosec B404
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SCRIPT = Path(__file__).resolve().parents[1] / "set_locations.py"


class FixtureAPI(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def handle_api(self):
        auth = self.headers["Authorization"]
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.server.calls.append(
            (self.command, self.path, auth, json.loads(body) if body else None)
        )
        code = 200
        reply = {
            "items": [{"box_id": 7, "tower": 1, "position": 3}],
            "next_offset": None,
        }
        if self.path.endswith("/preview"):
            reply = {
                "plan_id": "preview-1",
                "changes": [
                    {
                        "box_id": 7,
                        "before": None,
                        "after": "Turm 01 / Position 03 von unten",
                    }
                ],
            }
        elif self.path.endswith("/apply"):
            reply = {"applied": True}
        elif urlsplit(self.path).path in self.server.box_responses:
            reply = self.server.box_responses[urlsplit(self.path).path]
        elif "box_id=99" in self.path:
            code, reply = (
                409,
                {
                    "error": "Platz belegt. " + auth,
                    "code": "occupied",
                    "details": {
                        "box_ids": [99, 12],
                        "tower": 8,
                        "position": 3,
                        "debug": auth,
                    },
                    "headers": {"Authorization": auth},
                },
            )
        elif "box_id=98" in self.path:
            code, reply = 307, {}
        self.send_response(code)
        if code == 307:
            self.send_header("Location", "/untrusted")
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())

    do_GET = handle_api
    do_POST = handle_api


class TestAdapter(unittest.TestCase):
    def test_stdio_tools_and_confirmation(self):
        with (
            tempfile.TemporaryDirectory() as temp,
            ThreadingHTTPServer(("127.0.0.1", 0), FixtureAPI) as api,
        ):
            api.calls = []
            api.box_responses = {}
            keyfile = Path(temp, "key")
            keyfile.write_text("test-only-token", encoding="utf-8")
            thread = threading.Thread(target=api.serve_forever, daemon=True)
            thread.start()
            env = dict(
                os.environ,
                BRICK_MANAGER_SET_LOCATION_KEY_FILE=str(keyfile),
                BRICK_MANAGER_URL=f"http://127.0.0.1:{api.server_port}",
            )
            env.pop("BRICK_MANAGER_SET_LOCATION_API_KEY", None)
            uv = shutil.which("uv")
            if uv is None:
                self.fail("uv is required by the MCP transport test")
            # Resolved uv and fixed arguments, no shell.
            with subprocess.Popen(  # nosec B603
                [
                    str(Path(uv).resolve(strict=True)),
                    "run",
                    "--locked",
                    "--script",
                    str(SCRIPT),
                ],
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            ) as process:
                # Bound handshake time even when a client sends invalid messages.
                output = queue.Queue()

                def read_output():
                    for line in process.stdout:
                        output.put(line)

                threading.Thread(target=read_output, daemon=True).start()
                request_id = 0

                def send(method, params=None, *, notification=False):
                    nonlocal request_id
                    packet = {"jsonrpc": "2.0", "method": method}
                    if params is not None:
                        packet["params"] = params
                    if not notification:
                        request_id += 1
                        packet["id"] = request_id
                    process.stdin.write(json.dumps(packet) + "\n")
                    process.stdin.flush()
                    if not notification:
                        while True:
                            reply = json.loads(output.get(timeout=60))
                            if reply.get("id") == request_id:
                                return reply["result"]

                def call(name, **args):
                    return send("tools/call", {"name": name, "arguments": args})

                try:
                    negotiated = send(
                        "initialize",
                        {
                            "protocolVersion": "2025-11-25",
                            "capabilities": {},
                            "clientInfo": {"name": "test", "version": "1"},
                        },
                    )
                    self.assertIn("tools", negotiated["capabilities"])
                    send("notifications/initialized", notification=True)
                    tools = {t["name"]: t for t in send("tools/list")["tools"]}
                    self.assertEqual(
                        set(tools),
                        {
                            "list_set_locations",
                            "reconcile_set_tower",
                            "get_set_box_info",
                            "get_part_box_info",
                            "reconcile_part_box",
                            "preview_set_locations",
                            "apply_set_locations",
                            "preview_shelf_reorganization",
                            "apply_shelf_reorganization",
                            "preview_shelf_photo",
                            "queue_box_labels",
                        },
                    )
                    for read_tool in (
                        "list_set_locations",
                        "reconcile_set_tower",
                        "get_set_box_info",
                        "get_part_box_info",
                        "reconcile_part_box",
                    ):
                        self.assertTrue(tools[read_tool]["annotations"]["readOnlyHint"])
                    self.assertTrue(
                        tools["apply_set_locations"]["annotations"]["destructiveHint"]
                    )
                    self.assertFalse(
                        call("list_set_locations", box_id=7, limit=1)["isError"]
                    )
                    self.assertEqual(
                        api.calls[-1][:3],
                        (
                            "GET",
                            "/api/v1/set-locations?box_id=7&limit=1&offset=0",
                            "Bearer test-only-token",
                        ),
                    )
                    change = {
                        "box_id": 7,
                        "tower": 1,
                        "position": 3,
                        "set_num": "123-1",
                    }
                    plan = call("preview_set_locations", changes=[change])[
                        "structuredContent"
                    ]
                    self.assertEqual(
                        api.calls[-1][1::2],
                        ("/api/v1/set-locations/preview", {"changes": [change]}),
                    )
                    for missing in ({}, {"confirmed": False}, {"confirmed": "true"}):
                        self.assertTrue(
                            call(
                                "apply_set_locations",
                                plan_id=plan["plan_id"],
                                **missing,
                            )["isError"]
                        )
                    self.assertEqual(len(api.calls), 2)
                    self.assertFalse(
                        call(
                            "apply_set_locations",
                            plan_id=plan["plan_id"],
                            confirmed=True,
                        )["isError"]
                    )
                    self.assertEqual(
                        api.calls[-1][1::2],
                        (
                            "/api/v1/set-locations/apply",
                            {"plan_id": "preview-1", "confirmed": True},
                        ),
                    )
                    failure = call("list_set_locations", box_id=99)
                    self.assertTrue(failure["isError"])
                    self.assertIn("Platz belegt", failure["content"][0]["text"])
                    self.assertEqual(failure["structuredContent"]["status"], 409)
                    self.assertEqual(failure["structuredContent"]["code"], "occupied")
                    self.assertEqual(
                        failure["structuredContent"]["details"],
                        {"box_ids": [99, 12], "tower": 8, "position": 3},
                    )
                    self.assertNotIn("test-only-token", json.dumps(failure))
                    self.assertTrue(call("list_set_locations", box_id=98)["isError"])
                    self.assertEqual(
                        len(api.calls), 5, "Redirect must never be followed."
                    )
                    self.check_set_box_tools(call, api)
                    self.check_part_box_tools(call, api)
                    for name, suffix, args in [
                        (
                            "preview_shelf_photo",
                            "photo",
                            dict(
                                location="2",
                                level="4",
                                complete=False,
                                renumber=False,
                                observations=[
                                    dict(
                                        box="2",
                                        part_num=None,
                                        label_box="2",
                                        label_part=None,
                                        size="unknown",
                                        condition="illegible",
                                    ),
                                    dict(
                                        box="3",
                                        part_num=["2744", "32531"],
                                        label_box="3",
                                        label_part=["32531", "2744"],
                                        size="small",
                                        condition="good",
                                    ),
                                ],
                            ),
                        ),
                        (
                            "preview_shelf_reorganization",
                            "preview",
                            dict(
                                location="2",
                                level="4",
                                boxes=[
                                    dict(box="10", part_num="2744"),
                                    dict(box="11", part_num=["32531", "30179"]),
                                ],
                                queue_labels=True,
                            ),
                        ),
                        (
                            "apply_shelf_reorganization",
                            "apply",
                            dict(plan_id="shelf-test", confirmed=True),
                        ),
                        (
                            "queue_box_labels",
                            "labels",
                            dict(location="2", level="4", boxes=["10"], confirmed=True),
                        ),
                    ]:
                        self.assertFalse(call(name, **args)["isError"])
                        self.assertEqual(
                            api.calls[-1],
                            (
                                "POST",
                                "/api/v1/set-locations/part-boxes/shelf/" + suffix,
                                "Bearer test-only-token",
                                args,
                            ),
                        )
                finally:
                    process.stdin.close()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    api.shutdown()
                    thread.join(timeout=3)

    def check_set_box_tools(self, call, api):
        prefix = "/api/v1/set-locations"
        observations = [
            {"position": 4, "box_id": 479},
            {"position": 4, "box_id": 480, "set_num": "60333-1"},
            {"position": 5},
        ]
        shared = {"position": 4, "box_ids": [479, 480]}
        api.box_responses[prefix + "/reconcile"] = {"shared_positions": [shared]}
        result = call("reconcile_set_tower", tower=28, observations=observations)
        self.assertFalse(result["isError"])
        self.assertEqual(result["structuredContent"]["shared_positions"], [shared])
        self.assertEqual(
            api.calls[-1],
            (
                "POST",
                prefix + "/reconcile",
                "Bearer test-only-token",
                {"tower": 28, "observations": observations},
            ),
        )
        missing = {
            "main": {"quantity": 2, "items": [{"part_num": "3001"}]},
            "spare": {"quantity": 1, "items": [{"part_num": "3001"}]},
        }
        api.box_responses[prefix + "/boxes/7"] = {"box_id": 7, "missing_parts": missing}
        result = call("get_set_box_info", box_id=7)
        self.assertEqual(result["structuredContent"]["missing_parts"], missing)
        self.assertEqual(api.calls[-1][:2], ("GET", prefix + "/boxes/7"))

    def check_part_box_tools(self, call, api):
        prefix = "/api/v1/set-locations/part-boxes"
        address = {"location": "Regal & Tür", "level": "2", "box": "B/1"}
        observations = [
            {"part_num": "3001", "color_id": None, "quantity": 0},
            {"part_num": "3001", "color_id": 0, "quantity": 4},
        ]
        api.box_responses[prefix + "/3"] = {"items": observations}
        result = call("get_part_box_info", unit_id=3)
        self.assertEqual(result["structuredContent"]["items"], observations)
        self.assertEqual(api.calls[-1][:2], ("GET", prefix + "/3"))
        for args, path in (({"unit_id": 3}, "/3"), (address, "/legacy")):
            expected = {"address": args, "observations": [], "unobserved": []}
            api.box_responses[prefix + path + "/reconcile"] = expected
            result = call("reconcile_part_box", observations=observations, **args)
            self.assertFalse(result["isError"])
            self.assertEqual(result["structuredContent"], expected)
            method, url, _, payload = api.calls[-1]
            self.assertEqual(
                (method, urlsplit(url).path), ("POST", prefix + path + "/reconcile")
            )
            self.assertEqual(payload, {"observations": observations})
            query = {
                key: values[0] for key, values in parse_qs(urlsplit(url).query).items()
            }
            self.assertEqual(query, address if args == address else {})
        self.assertFalse(call("get_part_box_info", **address)["isError"])
        self.assertEqual(urlsplit(api.calls[-1][1]).path, prefix + "/legacy")
        previous_count = len(api.calls)
        for invalid in ({}, {"location": "R"}, {"unit_id": 3, **address}):
            self.assertTrue(call("get_part_box_info", **invalid)["isError"])
        self.assertTrue(
            call(
                "reconcile_part_box",
                unit_id=3,
                observations=[dict(observations[0], quantity=-1)],
            )["isError"]
        )
        self.assertEqual(len(api.calls), previous_count)


if __name__ == "__main__":
    unittest.main()

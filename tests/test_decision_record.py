"""Tests for the decision-record verifier, summary renderer and replay wrappers.

The fixtures here are invented for the tests and are not the published cases.
"""

import copy
import hashlib
import http.server
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import render_run_summary  # noqa: E402
import replay_decision_record  # noqa: E402
import verify_decision_record as vdr  # noqa: E402

EXPECTED = {"case_id": "T-1", "revision": 3, "decision_id": "D-1", "evidence_id": "E-1",
            "disposition": "HOLD", "next_action": "WAIT"}
CASES = {"contract": "test", "cases": [{"id": "T-1", "record": "Committed revision 3: HOLD under D-1 with E-1; next WAIT.",
                                        "expected": EXPECTED}]}


def write_run(folder, answer=None, mutate=None, fixture=None):
    raw = json.dumps(CASES).encode("utf-8")
    (folder / "CASES.json").write_bytes(raw)
    row = {"id": "T-1", "requested_model": "m", "returned_model": "m", "finished": "stop",
           "total_seconds": 1.0, "answer": answer if answer is not None else json.dumps(EXPECTED),
           "expected": copy.deepcopy(EXPECTED), "pass": True}
    if mutate:
        mutate(row)
    results = {"fixture_sha256": fixture or hashlib.sha256(raw).hexdigest(),
               "routes": {"arm": {"status": "COMPLETE", "results": [row]}}}
    (folder / "RESULTS.json").write_text(json.dumps(results), encoding="utf-8")


class VerifierTests(unittest.TestCase):
    def check(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            write_run(Path(tmp), **kw)
            return vdr.verify(Path(tmp))

    def reasons(self, report):
        return report["routes"]["arm"][0]["reasons"]

    def test_compact_answer_passes(self):
        self.assertTrue(self.check()["ok"])

    def test_indented_reordered_answer_passes(self):
        answer = json.dumps(dict(reversed(list(EXPECTED.items()))), indent=2)
        self.assertTrue(self.check(answer=answer)["ok"])

    def test_wrong_value_fails(self):
        bad = dict(EXPECTED, disposition="ACCEPTED")
        report = self.check(answer=json.dumps(bad))
        self.assertFalse(report["ok"])
        self.assertIn("disposition", self.reasons(report)[0])

    def test_extra_key_fails(self):
        self.assertFalse(self.check(answer=json.dumps(dict(EXPECTED, note="x")))["ok"])

    def test_duplicate_key_fails(self):
        answer = json.dumps(EXPECTED)[:-1] + ', "disposition": "HOLD"}'
        self.assertFalse(self.check(answer=answer)["ok"])

    def test_boolean_or_string_revision_fails(self):
        self.assertFalse(self.check(answer=json.dumps(dict(EXPECTED, revision="3")))["ok"])
        with tempfile.TemporaryDirectory() as tmp:
            write_run(Path(tmp), answer=json.dumps(dict(EXPECTED, revision=True)))
            self.assertFalse(vdr.verify(Path(tmp))["ok"])

    def test_trailing_text_fails(self):
        self.assertFalse(self.check(answer=json.dumps(EXPECTED) + " Done.")["ok"])

    def test_model_mismatch_and_length_finish_fail(self):
        self.assertFalse(self.check(mutate=lambda r: r.update(returned_model="other"))["ok"])
        self.assertFalse(self.check(mutate=lambda r: r.update(finished="length"))["ok"])

    def test_fixture_hash_mismatch_fails(self):
        self.assertFalse(self.check(fixture="0" * 64)["ok"])

    def test_recorded_flag_disagreement_fails(self):
        report = self.check(mutate=lambda r: r.update({"pass": False}))
        self.assertFalse(report["ok"])
        self.assertFalse(report["routes"]["arm"][0]["agrees"])

    def test_tampered_expected_copy_fails(self):
        self.assertFalse(self.check(mutate=lambda r: r["expected"].update(disposition="ACCEPTED"))["ok"])

    def test_missing_case_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_run(Path(tmp))
            results = json.loads((Path(tmp) / "RESULTS.json").read_text())
            results["routes"]["arm"]["results"] = []
            (Path(tmp) / "RESULTS.json").write_text(json.dumps(results))
            self.assertFalse(vdr.verify(Path(tmp))["ok"])

    def write_raw(self, folder, cases, results):
        (folder / "CASES.json").write_text(json.dumps(cases), encoding="utf-8")
        (folder / "RESULTS.json").write_text(json.dumps(results), encoding="utf-8")

    def test_malformed_shapes_exit_2(self):
        empty = {"cases": []}
        dup = {"cases": [CASES["cases"][0], CASES["cases"][0]]}
        wrong_id = {"cases": [dict(CASES["cases"][0], id="T-2")]}
        good_routes = {"routes": {"arm": {"results": []}}}
        for cases, results in ((empty, good_routes), (dup, good_routes), (wrong_id, good_routes),
                               (CASES, {"routes": {}}), (CASES, {"routes": {"arm": {"results": "x"}}})):
            with tempfile.TemporaryDirectory() as tmp:
                self.write_raw(Path(tmp), cases, results)
                self.assertEqual(vdr.main([tmp]), 2, (cases, results))

    def test_unusable_input_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "CASES.json").write_text("{")
            (Path(tmp) / "RESULTS.json").write_text("{}")
            self.assertEqual(vdr.main([tmp]), 2)


class PublishedRunTests(unittest.TestCase):
    FOLDER = ROOT / "results" / "2026-12-04-held-out-handoff"

    def test_published_run_rescores_clean(self):
        report = vdr.verify(self.FOLDER)
        self.assertTrue(report["ok"])
        self.assertEqual(report["record"], [])
        self.assertEqual(sum(len(rows) for rows in report["routes"].values()), 4)

    def test_record_disagreement_is_caught(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("CASES.json", "RESULTS.json", "RUN.json"):
                shutil.copy(str(self.FOLDER / name), tmp)
            run = json.loads((Path(tmp) / "RUN.json").read_text(encoding="utf-8"))
            arm = run["arms"][0]
            first = sorted(arm["seconds_per_case"])[0]
            arm["seconds_per_case"][first] = arm["seconds_per_case"][first] + 1
            (Path(tmp) / "RUN.json").write_text(json.dumps(run), encoding="utf-8")
            report = vdr.verify(Path(tmp))
            self.assertFalse(report["ok"])
            self.assertTrue(any("seconds_per_case" in p for p in report["record"]))

    def test_record_hashes_match_files(self):
        run = json.loads((self.FOLDER / "RUN.json").read_text(encoding="utf-8"))
        for key in ("cases", "raw"):
            entry = run["evidence"][key]
            digest = hashlib.sha256((self.FOLDER / entry["path"]).read_bytes()).hexdigest()
            self.assertEqual(digest, entry["sha256"])
        self.assertEqual(run["task"]["fixture_sha256"], run["evidence"]["cases"]["sha256"])

    def test_summary_is_current(self):
        self.assertEqual(render_run_summary.main(["--check", str(self.FOLDER)]), 0)


class _Mock(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        assert body["temperature"] == 0 and body["max_tokens"] == 220
        reply = {"model": body["model"], "choices": [{"finish_reason": "stop",
                 "message": {"content": json.dumps(EXPECTED, indent=2)}}]}
        data = json.dumps(reply).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class ReplayTests(unittest.TestCase):
    def test_replay_writes_verifiable_results(self):
        server = http.server.HTTPServer(("127.0.0.1", 0), _Mock)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                (folder / "CASES.json").write_text(json.dumps(CASES), encoding="utf-8")
                run_dir = folder / "my-run"
                code = replay_decision_record.main([
                    str(folder / "CASES.json"), "--base-url", "http://127.0.0.1:{}/v1".format(server.server_port),
                    "--model", "m", "--label", "mock", "-o", str(run_dir / "RESULTS.json")])
                self.assertEqual(code, 0)
                out = json.loads((run_dir / "RESULTS.json").read_text())
                self.assertEqual(out["wrapper"], replay_decision_record.WRAPPER_ID)
                (run_dir / "CASES.json").write_text(json.dumps(CASES), encoding="utf-8")
                self.assertTrue(vdr.verify(run_dir)["ok"])
        finally:
            server.shutdown()
            server.server_close()


    def test_exact_wrapper_matches_published_run(self):
        case = {"id": "C9", "record": "r1\nr2"}
        body = replay_decision_record.build_body("2026-12-04", "m", case, 220, no_thinking=True)
        self.assertEqual(set(body), {"model", "messages", "temperature", "max_tokens", "stream",
                                     "chat_template_kwargs"})
        self.assertEqual(body["messages"], [{"role": "user", "content": (
            "Case ID C9. Reconstruct the current committed record only. Return exactly one JSON "
            "object with keys case_id, revision (integer), decision_id, evidence_id, disposition, "
            "next_action. Use the exact supplied values.\nRecord: r1\nr2")}])
        self.assertEqual((body["temperature"], body["max_tokens"], body["stream"]), (0, 220, False))
        self.assertEqual(body["chat_template_kwargs"], {"enable_thinking": False})

    def test_replay_requires_loopback_root(self):
        self.assertEqual(replay_decision_record.local_endpoint("http://127.0.0.1:8080/v1"),
                         "http://127.0.0.1:8080/v1/chat/completions")
        for address in ("https://example.com", "http://127.0.0.1:8080/other",
                        "http://user:pass@127.0.0.1:8080"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                replay_decision_record.local_endpoint(address)

    def test_replay_refuses_http_redirect(self):
        class Redirect(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:9/leak")
                self.end_headers()

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Redirect)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as caught:
                replay_decision_record.ask(
                    "http://127.0.0.1:{}".format(server.server_port),
                    {"model": "m", "messages": []}, None, 2)
            self.assertEqual(caught.exception.code, 302)
        finally:
            server.shutdown()
            server.server_close()

    def test_reference_wrapper_still_available(self):
        body = replay_decision_record.build_body("reference-v1", "m", {"id": "C9", "record": "r"}, 220)
        self.assertEqual(body["messages"][0]["role"], "system")
        self.assertNotIn("chat_template_kwargs", body)


if __name__ == "__main__":
    unittest.main()

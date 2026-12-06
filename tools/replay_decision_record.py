#!/usr/bin/env python3
"""Replay frozen decision-record cases against your own local model server.

Usage:
    python3 tools/replay_decision_record.py \
        --base-url http://127.0.0.1:8080 --model my-model --label "my setup" \
        results/2026-12-04-held-out-handoff/CASES.json -o my-results.json
    python3 tools/verify_decision_record.py <folder holding CASES.json and my-results.json renamed RESULTS.json>

Two wrappers are available. The default, --wrapper 2026-12-04, sends the exact
prompt and request settings used for the published December 4 run: one user
message, temperature 0, a 220-token cap and no streaming. Add --no-thinking for
a model whose chat template takes enable_thinking; the December 4 run sent it
for the Qwen3.8 setup. --wrapper reference-v1 is the earlier documented
reference prompt with a system message. Either way a replay is a new
observation of your setup; the output names the wrapper used.

The server must speak the OpenAI-compatible /v1/chat/completions API at a
loopback address; use your own tunnel for a remote host. Set an
API key, if your server needs one, in the environment variable named by
--api-key-env. Nothing is sent anywhere except --base-url.
Standard library only; Python 3.9 and later.
"""

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from urllib.parse import urlsplit, urlunsplit
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_decision_record import FIELDS, compare, parse_answer  # noqa: E402

WRAPPER_ID = "local-model-bench/decision-wrapper/2026-12-04"
REFERENCE_ID = "local-model-bench/reference-decision-wrapper/v1"
WRAPPERS = {"2026-12-04": WRAPPER_ID, "reference-v1": REFERENCE_ID}
SYSTEM = (
    "You read one handoff record and report its committed decision. "
    "Reply with exactly one JSON object and nothing else. The object has exactly these keys: "
    + ", ".join(FIELDS)
    + ". revision is an integer. Take every value from the record."
)


def exact_prompt(case):
    """The user message sent on December 4, 2026, byte for byte."""
    return (
        "Case ID {}. Reconstruct the current committed record only. "
        "Return exactly one JSON object with keys case_id, revision (integer), decision_id, "
        "evidence_id, disposition, next_action. Use the exact supplied values.\n"
        "Record: {}".format(case["id"], case["record"])
    )


def build_body(wrapper, model, case, max_tokens, no_thinking=False):
    if wrapper == "2026-12-04":
        body = {"model": model, "messages": [{"role": "user", "content": exact_prompt(case)}],
                "temperature": 0, "max_tokens": max_tokens, "stream": False}
    else:
        body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": SYSTEM},
                             {"role": "user", "content": case["record"]}]}
    if no_thinking:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    return body


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def local_endpoint(base_url):
    parsed = urlsplit(base_url)
    if (parsed.scheme not in ("http", "https")
            or parsed.hostname not in ("localhost", "127.0.0.1", "::1")
            or parsed.username is not None or parsed.password is not None
            or parsed.path not in ("", "/", "/v1", "/v1/")
            or parsed.query or parsed.fragment):
        raise ValueError("--base-url must be a loopback server root, optionally ending in /v1")
    return urlunsplit((parsed.scheme, parsed.netloc, "/v1/chat/completions", "", ""))


def ask(base_url, payload, api_key, timeout):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(local_endpoint(base_url), data=body,
                                 headers={"Content-Type": "application/json"})
    if api_key:
        req.add_header("Authorization", "Bearer " + api_key)
    start = time.monotonic()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.monotonic() - start, 3)
    choice = data["choices"][0]
    return data.get("model"), choice.get("finish_reason"), choice["message"].get("content"), elapsed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("cases", type=Path)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--label", required=True, help="a short name for your setup")
    parser.add_argument("--wrapper", choices=sorted(WRAPPERS), default="2026-12-04")
    parser.add_argument("--no-thinking", action="store_true",
                        help="send chat_template_kwargs enable_thinking false")
    parser.add_argument("--max-tokens", type=int, default=220)
    parser.add_argument("--api-key-env", default=None)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args(argv)

    raw = args.cases.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    api_key = os.environ.get(args.api_key_env) if args.api_key_env else None
    rows = []
    for case in doc["cases"]:
        payload = build_body(args.wrapper, args.model, case, args.max_tokens, args.no_thinking)
        returned, finish, answer, elapsed = ask(args.base_url, payload, api_key, args.timeout)
        parsed, why = parse_answer(answer)
        ok = (returned == args.model and finish == "stop" and why is None
              and not compare(parsed, case["expected"]))
        rows.append({"id": case["id"], "requested_model": args.model, "returned_model": returned,
                     "finished": finish, "total_seconds": elapsed, "answer": answer,
                     "expected": case["expected"], "pass": ok})
        print("{} {} {:.3f}s".format(case["id"], "pass" if ok else "FAIL", elapsed))
    out = {"fixture_sha256": hashlib.sha256(raw).hexdigest(), "wrapper": WRAPPERS[args.wrapper],
           "max_tokens": args.max_tokens, "no_thinking": args.no_thinking,
           "routes": {args.label: {"status": "COMPLETE", "results": rows}}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("wrote {}".format(args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())

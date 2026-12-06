#!/usr/bin/env python3
"""Re-score a decision-record run from its frozen cases and raw answers.

Usage:
    python3 tools/verify_decision_record.py results/2026-12-04-held-out-handoff

The folder must hold CASES.json and RESULTS.json. The check is independent of
the program that produced RESULTS.json: expected values come from CASES.json,
and each recorded answer is parsed and compared field by field.

A case passes only when all of these hold:
  * the requested model is non-empty and equals the returned model;
  * the finish reason is "stop";
  * the answer is exactly one JSON object (no extra text, no duplicate keys);
  * the object has exactly the six required keys;
  * every value equals the value in CASES.json, with revision an integer.

Whitespace and key order inside the answer do not matter. The script also
confirms that RESULTS.json names the SHA-256 of the CASES.json bytes, that its
copy of each expected record matches CASES.json, that every route answers every
case once, and that each recorded pass flag agrees with the re-score. When
the folder also holds RUN.json, its hashes, case list, arm labels, pass counts,
finish reasons, timings and model names must match the raw files.

Exit status: 0 when every case passes and every recorded flag agrees,
1 when any case fails or disagrees, 2 when an input file is unusable.
Standard library only; runs on Python 3.9 and later.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

FIELDS = ("case_id", "revision", "decision_id", "evidence_id", "disposition", "next_action")


class InputError(Exception):
    pass


def _no_duplicates(pairs):
    keys = [k for k, _ in pairs]
    dupes = sorted({k for k in keys if keys.count(k) > 1})
    if dupes:
        raise ValueError("duplicate keys: " + ", ".join(dupes))
    return dict(pairs)


def _reject_constant(name):
    raise ValueError("non-standard JSON constant: " + name)


def parse_answer(text):
    """Return (object, None) or (None, reason)."""
    if not isinstance(text, str):
        return None, "answer is not a string"
    try:
        value = json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
    except ValueError as exc:
        return None, "answer is not one JSON object ({})".format(exc)
    if not isinstance(value, dict):
        return None, "answer is JSON but not an object"
    return value, None


def compare(answer, expected):
    reasons = []
    keys = set(answer)
    missing = [f for f in FIELDS if f not in keys]
    extra = sorted(keys - set(FIELDS))
    if missing:
        reasons.append("missing keys: " + ", ".join(missing))
    if extra:
        reasons.append("unexpected keys: " + ", ".join(extra))
    for field in FIELDS:
        if field not in answer:
            continue
        got, want = answer[field], expected[field]
        if field == "revision":
            if isinstance(got, bool) or not isinstance(got, int):
                reasons.append("revision is not an integer")
                continue
        if got != want:
            reasons.append("{}: got {!r}, expected {!r}".format(field, got, want))
    return reasons


def load_json(path):
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise InputError("cannot read {}: {}".format(path, exc))
    try:
        return raw, json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (UnicodeDecodeError, ValueError) as exc:
        raise InputError("{} is not valid JSON: {}".format(path, exc))


def verify(folder):
    cases_raw, cases_doc = load_json(folder / "CASES.json")
    _, results_doc = load_json(folder / "RESULTS.json")

    try:
        case_list = cases_doc["cases"]
        routes = results_doc["routes"]
        ids = [c["id"] for c in case_list]
        cases = {c["id"]: c["expected"] for c in case_list}
    except (KeyError, TypeError) as exc:
        raise InputError("unexpected file shape: missing {}".format(exc))
    if not cases:
        raise InputError("CASES.json defines no cases")
    if len(ids) != len(cases):
        raise InputError("CASES.json repeats a case id")
    if not isinstance(routes, dict) or not routes:
        raise InputError("RESULTS.json defines no routes")
    for cid, exp in cases.items():
        if not isinstance(exp, dict) or set(exp) != set(FIELDS):
            raise InputError("CASES.json {} does not define exactly the six fields".format(cid))
        if exp["case_id"] != cid:
            raise InputError("CASES.json {} has expected case_id {!r}".format(cid, exp["case_id"]))
    for route, body in routes.items():
        if not isinstance(body, dict) or not isinstance(body.get("results"), list):
            raise InputError("RESULTS.json route {!r} has no results list".format(route))

    report = {"fixture": {}, "routes": {}, "ok": True}
    digest = hashlib.sha256(cases_raw).hexdigest()
    named = results_doc.get("fixture_sha256")
    report["fixture"] = {"sha256": digest, "named_in_results": named, "match": digest == named}
    if digest != named:
        report["ok"] = False

    for route, body in sorted(routes.items()):
        rows = body["results"]
        seen = {}
        out = []
        for row in rows:
            cid = row.get("id")
            seen[cid] = seen.get(cid, 0) + 1
            reasons = []
            if cid not in cases:
                reasons.append("case not in CASES.json")
                expected = None
            else:
                expected = cases[cid]
                if row.get("expected") != expected:
                    reasons.append("RESULTS.json copy of expected differs from CASES.json")
            req, ret = row.get("requested_model"), row.get("returned_model")
            if not req or req != ret:
                reasons.append("model identity: requested {!r}, returned {!r}".format(req, ret))
            if row.get("finished") != "stop":
                reasons.append("finish reason {!r}".format(row.get("finished")))
            answer, why = parse_answer(row.get("answer"))
            if why:
                reasons.append(why)
            elif expected is not None:
                reasons.extend(compare(answer, expected))
            passed = not reasons
            recorded = row.get("pass")
            agrees = recorded is passed
            if not passed or not agrees:
                report["ok"] = False
            out.append({"case": cid, "pass": passed, "recorded_pass": recorded,
                        "agrees": agrees, "reasons": reasons})
        for cid in cases:
            if seen.get(cid, 0) != 1:
                report["ok"] = False
                out.append({"case": cid, "pass": False, "recorded_pass": None, "agrees": False,
                            "reasons": ["answered {} times, expected once".format(seen.get(cid, 0))]})
        report["routes"][route] = out
    run_path = folder / "RUN.json"
    if run_path.exists():
        report["record"] = check_record(run_path, cases_raw, results_doc, cases)
        if report["record"]:
            report["ok"] = False
    return report


def check_record(run_path, cases_raw, results_doc, cases):
    """Return a list of disagreements between RUN.json and the raw files."""
    _, run = load_json(run_path)
    problems = []
    digest = hashlib.sha256(cases_raw).hexdigest()
    if run.get("task", {}).get("fixture_sha256") != digest:
        problems.append("RUN.json fixture_sha256 differs from CASES.json")
    if sorted(run.get("task", {}).get("cases", [])) != sorted(cases):
        problems.append("RUN.json case list differs from CASES.json")
    raw_hash = hashlib.sha256((run_path.parent / "RESULTS.json").read_bytes()).hexdigest()
    if run.get("evidence", {}).get("raw", {}).get("sha256") != raw_hash:
        problems.append("RUN.json raw sha256 differs from RESULTS.json")
    arms = {a.get("label"): a for a in run.get("arms", [])}
    if set(arms) != set(results_doc["routes"]):
        problems.append("RUN.json arm labels differ from RESULTS.json routes")
    for label, arm in arms.items():
        rows = results_doc["routes"].get(label, {}).get("results", [])
        by_id = {r.get("id"): r for r in rows}
        res = arm.get("result", {})
        if res.get("total") != len(rows) or res.get("passed") != sum(1 for r in rows if r.get("pass") is True):
            problems.append("{}: passed/total differ from RESULTS.json".format(label))
        if res.get("finish") != [r.get("finished") for r in rows]:
            problems.append("{}: finish list differs from RESULTS.json".format(label))
        if arm.get("seconds_per_case") != {cid: r.get("total_seconds") for cid, r in by_id.items()}:
            problems.append("{}: seconds_per_case differ from RESULTS.json".format(label))
        for key in ("requested_model", "returned_model"):
            if any(r.get(key) != arm.get(key) for r in rows):
                problems.append("{}: {} differs from RESULTS.json".format(label, key))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folder", type=Path, help="folder holding CASES.json and RESULTS.json")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)
    try:
        report = verify(args.folder)
    except InputError as exc:
        print("input error: {}".format(exc), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        fx = report["fixture"]
        print("fixture sha256 {} {}".format(fx["sha256"], "matches RESULTS.json" if fx["match"] else "DOES NOT match RESULTS.json"))
        total = passed = 0
        for route, rows in report["routes"].items():
            for r in rows:
                total += 1
                passed += r["pass"]
                flag = "pass" if r["pass"] else "FAIL"
                note = "" if r["agrees"] else "  (recorded pass={!r})".format(r["recorded_pass"])
                print("{:<12} {:<8} {}{}".format(route, r["case"], flag, note))
                for reason in r["reasons"]:
                    print("    - " + reason)
        for problem in report.get("record", []):
            print("RUN.json: " + problem)
        if "record" in report and not report["record"]:
            print("RUN.json agrees with CASES.json and RESULTS.json")
        print("{} of {} pass; {}".format(passed, total, "all checks agree" if report["ok"] else "CHECK FAILED"))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

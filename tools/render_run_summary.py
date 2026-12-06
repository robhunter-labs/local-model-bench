#!/usr/bin/env python3
"""Render a run's SUMMARY.md from its RUN.json, or check that it is current.

Usage:
    python3 tools/render_run_summary.py results/2026-12-04-held-out-handoff
    python3 tools/render_run_summary.py --check results/2026-12-04-held-out-handoff

The summary is generated, never hand-edited, so the repository page cannot say
more than the record. --check exits 1 when a SUMMARY.md differs from what its
RUN.json renders. Standard library only; Python 3.9 and later.
"""

import argparse
import json
import sys
from pathlib import Path

REQUIRED = ("schema", "run_id", "record_version", "date", "status", "question", "task",
            "conditions", "harness", "arms", "grades", "failures", "related", "hardware",
            "limitations", "reproducibility", "rights", "evidence", "corrections")
STATUSES = ("proposed", "configured", "observed", "independently reproduced", "superseded")
WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}


def count(n, noun):
    return "{} {}{}".format(WORDS.get(n, n), noun, "" if n == 1 else "s")


def render(run):
    missing = [k for k in REQUIRED if k not in run]
    if missing:
        raise ValueError("RUN.json is missing: " + ", ".join(missing))
    if run["schema"] != "local-model-bench/run/v1":
        raise ValueError("unexpected schema " + repr(run["schema"]))
    if run["status"] not in STATUSES:
        raise ValueError("unknown status " + repr(run["status"]))
    task, cond = run["task"], run["conditions"]
    lines = [
        "<!-- Generated from RUN.json by tools/render_run_summary.py. Do not edit by hand. -->",
        "",
        "# " + run["question"],
        "",
        "**{}** · {} · record version {}{}".format(
            run["status"].capitalize(), run["date"], run["record_version"],
            " · supersedes " + run["supersedes"] if run.get("supersedes") else ""),
        "",
        task["description"],
        "",
        task["spec"],
        "",
        "Cases: {}, {} content, {} each. Conditions: {}; tools {}; temperature {}; "
        "{}-token cap.".format(
            ", ".join(task["cases"]), task["content"], count(task["runs_per_case"], "run"), cond["client"],
            "on" if cond["tools"] else "off", cond["temperature"], cond["max_tokens"]),
        "",
        "Pass rule, as the run owner describes it (the run's own script is not published): {}. "
        "The independent re-score below applies this rule: {}.".format(
            cond["run_owner_rule"], cond["rescore_rule"]),
        "",
        "| Setup | Weights | Runtime | Passed | Seconds per case |",
        "| --- | --- | --- | --- | --- |",
    ]
    for arm in run["arms"]:
        art, rt, res = arm["artifact"], arm["runtime"], arm["result"]
        secs = ", ".join("{} {}".format(k, v) for k, v in arm["seconds_per_case"].items())
        lines.append("| {} | {} | {} {} | {} of {} | {} |".format(
            arm["model"], art["repository"], rt["name"], rt["release"],
            res["passed"], res["total"], secs))
    lines += ["", "## Setup", ""]
    for arm in run["arms"]:
        art, rt = arm["artifact"], arm["runtime"]
        if art.get("revision"):
            rev = "Weights from {} at revision `{}`.".format(art["repository"], art["revision"])
        else:
            rev = "Weights from {}; revision `{}` checked. {}".format(
                art["repository"], art["revision_observed"], art["revision_note"])
        settings = ", ".join("{} {}".format(k, v) for k, v in rt["settings"].items())
        lines.append("- **{}** (base model {}). {} Runtime {} {}, commit `{}`; server settings: {}. {}".format(
            arm["model"], art["base_model"], rev, rt["name"], rt["release"], rt["commit"],
            settings, rt["witness"]))
    h = run["harness"]
    lines.append("- **Harness.** {}, SHA-256 `{}`; {}.".format(
        h["name"][:1].upper() + h["name"][1:], h["sha256"], "published" if h["public"] else "not published"))
    lines += ["", "## Grades", ""]
    for key in ("infrastructure", "correctness", "efficiency"):
        lines.append("- **{}.** {}".format(key.capitalize(), run["grades"][key]))
    if run.get("independent_check"):
        lines += ["", run["independent_check"]]
    lines += ["", "## Failures and related runs", ""]
    lines.append("- Failures in this run: " + ("none." if not run["failures"] else "; ".join(run["failures"]) + "."))
    for rel in run["related"]:
        access = "" if rel.get("public", True) else " (Private evidence, not in this repository; summary only.)"
        lines.append("- `{}` ({}): {}{}".format(rel["run_id"], rel["status"], rel["relation"], access))
    lines += ["", "## Limits", ""]
    lines += ["- " + item for item in run["limitations"]]
    rep = run["reproducibility"]
    lines += ["", "## Reproduce", "",
              "Status: **{}**. {}".format(rep["status"], rep["note"]), "",
              "Available: " + "; ".join(rep["available"]) + ".", "",
              "Missing: " + "; ".join(rep["missing"]) + ".", "",
              "Re-score the recorded answers: `python3 tools/verify_decision_record.py results/{}`".format(run["run_id"]),
              "", "| Pinned item | Digest |", "| --- | --- |"]
    for arm in run["arms"]:
        art, rt = arm["artifact"], arm["runtime"]
        files = art.get("files") or [{"file": art["file"], "sha256": art["sha256"]}]
        for f in files:
            lines.append("| {} `{}` | `{}` |".format(art["repository"], f["file"], f["sha256"]))
        lines.append("| {} `{}` | `{}` |".format(rt["name"], rt["archive"], rt["archive_sha256"]))
    ev = run["evidence"]
    lines.append("| `{}` | `{}` |".format(ev["cases"]["path"], ev["cases"]["sha256"]))
    lines.append("| `{}` | `{}` |".format(ev["raw"]["path"], ev["raw"]["sha256"]))
    lines += ["", "## Hardware and rights", "",
              "{}; {}.".format(run["hardware"]["machine"], count(run["hardware"]["hosts"], "host")), ""]
    rights = run["rights"]
    for name, text in rights["weights"].items():
        lines.append("- {}: {}".format(name, text))
    for name, text in rights["runtimes"].items():
        lines.append("- {}: {}".format(name, text))
    lines.append("- " + rights["redistribution"])
    lines += ["", "## Corrections", ""]
    lines.append("None." if not run["corrections"] else "\n".join("- " + c for c in run["corrections"]))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    stale = 0
    for folder in args.folders:
        run = json.loads((folder / "RUN.json").read_text(encoding="utf-8"))
        text = render(run)
        target = folder / "SUMMARY.md"
        if args.check:
            current = target.read_text(encoding="utf-8") if target.exists() else None
            if current != text:
                stale += 1
                print("stale: {}".format(target), file=sys.stderr)
        else:
            target.write_text(text, encoding="utf-8")
            print("wrote {}".format(target))
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())

# Replay the held-out handoff cases on your own machine

Two ways to check this result. Neither needs the original host.

**1. Re-score the recorded answers.** This checks that every published answer
meets the pass rule, using only CASES.json and RESULTS.json, and that the
numbers in RUN.json match those files:

```sh
python3 tools/verify_decision_record.py results/2026-12-04-held-out-handoff
```

Expected output ends with `4 of 4 pass; all checks agree`.

**2. Run the cases against your own model.** Download a pinned model and runtime
from the table in SUMMARY.md, check the SHA-256 of every file, and start an
OpenAI-compatible server on loopback. Then:

```sh
mkdir -p my-run
python3 tools/replay_decision_record.py \
  --base-url http://127.0.0.1:8080 --model <your model id> --label "<your setup>" \
  results/2026-12-04-held-out-handoff/CASES.json -o my-run/RESULTS.json
cp results/2026-12-04-held-out-handoff/CASES.json my-run/
python3 tools/verify_decision_record.py my-run
```

`--base-url` works with or without a trailing `/v1`. By default the replay
sends the exact requests used on December 4: the same prompt, temperature 0, a
220-token cap and no streaming. For a model whose chat template takes a
thinking switch, add `--no-thinking`; the December 4 run sent it for the
Qwen3.8 setup. `--wrapper reference-v1` keeps the earlier reference prompt. A
replay is still a new observation of your setup. If you report a replay, include the model file digest, runtime release and
server settings (context size, reasoning or thinking setting), as SUMMARY.md
does for the original run. A failure is as useful to report as a pass.

The replay command accepts a loopback server root only, ignores ambient HTTP
proxy settings, and does not follow redirects. Use your own tunnel if the model
runs on another machine. The cases are invented and contain no personal or
customer data.

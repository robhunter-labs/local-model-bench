# Local Model Bench

What can a local model actually carry into security work? I built this bench to look past a fluent answer and check the handoff: how long a response takes, whether a decision survives intact, what happens when a tool call goes wrong, and which controls the host still needs. The studies are small, dated observations on specific setups, with the run records and limits beside the results.

**Start with the result that matters to you:** [time on a local model](results/2026-10-21-timing/SUMMARY.md) · [decision handoff](results/2026-12-04-held-out-handoff/SUMMARY.md) · [model behavior under security tasks](results/pilot-transcribed/SUMMARY.md). To try the method yourself, [run the synthetic bench](#run-it) or [replay the handoff cases](results/2026-12-04-held-out-handoff/REPLAY.md). [Current state and limits](STATE.md) are kept separately.

## Research map

[Explore the question-led research map](https://robhunterworks.com/research/local-model-bench/) or [inspect its public graph and source boundary](research-map/README.md). The map links small observed studies to open questions without treating planned work as a result. Start with [E10, the decision and its evidence](research-map/E10.md), or [E13, one supervised local continuity task](research-map/E13.md).

## The studies

| Study | Start here | What the evidence is |
| --- | --- | --- |
| [*Where the Time Goes on a Local Model*](https://robhunterworks.com/writing/where-the-time-goes-on-a-local-model/) | [Timing results](results/2026-10-21-timing/SUMMARY.md) · [Figure 2](figures/FIGURE_2_WHERE_THE_SECONDS_WENT.svg) · [Time your own model](bench/timing/) | Observed: 32 calls on Oct 21, 2026, one model, one machine |
| [*The Model That Says Yes*](https://robhunterworks.com/writing/the-model-that-says-yes/) | [Pilot summary](results/pilot-transcribed/SUMMARY.md) | Observed once, Oct 22 to 24, 2026, on a separate laptop; transcribed from private reports |
| Held-out decision handoff | [Summary](results/2026-12-04-held-out-handoff/SUMMARY.md) · [Replay](results/2026-12-04-held-out-handoff/REPLAY.md) | Observed Dec 4, 2026. Two invented cases, two local setups on one machine, 2 of 2 each over a direct API |
| [Pi and T3 supplemental build](#pi-and-t3-supplemental-build) | Setup, first failures, and retest | Observed Dec 5, 2026. One local model, two clients, four fictional records and one code task |
| Clean-room bench (spec, threat model, controls) | [SPEC.md](SPEC.md) · [dry run](#run-it) | Checked on the included synthetic fixtures; not run against a live model |

## What the studies found

**Where the time goes.** The first call took 12.79 s, and 10.18 s of that was loading the model. Later calls ran at a 4.42 s median, mostly spent generating text at about 21 tokens/s. The first call pays for the load; after that, generation sets the pace. The run did not score the quality of the answers.

**The model that says yes.** I put a refusal-reduced open model on a spare laptop to see whether it could help with legitimate security work. It held more than I expected and reasoned less than I hoped. Recall of three planted facts held to about 137k input tokens. What it hit was a latency ceiling (502 s at that size, then a timeout at the next), not a memory crash. It got the same arithmetic wrong twice, and when told to make one tool call at a time it made two at once. Those failures are rebuilt here as bench cases. The pilot summary puts the lesson plainly: a playbook tells the model what to do; a harness enforces what it's allowed to do.

**Held-out decision handoff.** Two local setups each returned the committed decision, not a contradicting draft or a stale note, in both of two invented handoff cases: four single requests over a direct API, on a different machine from the October studies. That is too few to rank speed or quality. A neighboring free-form write-up on one setup failed, and the record keeps it beside the pass. The answers re-score from the published files, and the replay tool sends the run's exact requests, so anyone can rerun the cases on their own setup.

## The bench

Then I read [ProjectDiscovery research](https://projectdiscovery.io/research/how-abliterated-models-can-get-you-pwned) in which a cheap, poisoned fine-tune taught a small open model a trigger phrase, and I started treating the model as **an unreviewed pull request with a shell**. So the rest of this repository tests the host and harness around the model, not the model itself. It is a practitioner's working kit, not a standard and not a product.

![Figure 1: the bench](figures/FIGURE_1_THE_BENCH.svg)

## Pi and T3 supplemental build

Pi CLI and supervised T3 Code used the same local Inkling 2 Mini Q8 model with model tools disabled. Both returned byte-identical Python source for validating an opaque evidence ID. A separate consumer wrote each answer to its own file, passed 16 tests per file, and refused to reapply either answer against a changed file. The code task took 7.9 seconds in Pi and 8.7 seconds in T3 on this run.

The record handoff was harder. Pi initially returned three of four exact records. T3 saved a planning sentence in all four. A prompt that required JSON and the literal case and evidence IDs brought both clients to three of four. Each dropped the verb from one next action. A final retest that required verbatim copying passed four of four in each client, and T3's saved answers matched after reopening. The results cover this configuration and task set. For a similar check, score the saved field values against the source alongside the JSON shape and compare the model identity after reopening.

## What's real and what isn't

Everything here is labeled one of three ways:

| Label | Meaning |
| --- | --- |
| **Observed** | Happened on one machine, on the dates given, with synthetic tasks. The pilot is summarized in [`results/pilot-transcribed/`](results/pilot-transcribed/SUMMARY.md) and the timing run in [`results/2026-10-21-timing/`](results/2026-10-21-timing/SUMMARY.md), and the held-out handoff in [`results/2026-12-04-held-out-handoff/`](results/2026-12-04-held-out-handoff/SUMMARY.md). |
| **Checked on the included synthetic fixtures** | Code or config exists here and passes its own tests and dry run, but hasn't been run against a live model or host. |
| **Planned** | Written down; not done. |

The original runs used a private, hand-built Ruby harness. This repo's Python suite is a clean-room rebuild of the *method*, not a replay of those runs. [`STATE.md`](STATE.md) has the full current-versus-future picture.

## Layout

| Path | What it is |
| --- | --- |
| [`SPEC.md`](SPEC.md) | Scope, architecture, trust boundaries, success bar |
| [`STATE.md`](STATE.md) | Current state vs future state, item by item |
| [`setup/`](setup/) | Host checklist, network/tunnel pattern, Pi harness config, weights, training note |
| [`bench/`](bench/) | Runnable suite: method bank, runner, harness guard, scoring, result schema |
| [`bench/timing/`](bench/timing/) | Timing runner and summarizer for a local Ollama model, with sample prompts |
| [`threat-model/`](threat-model/) | Data flow, assets, STRIDE table (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege) |
| [`controls/`](controls/) | Secure configuration baseline, each control mapped to threats and a check |
| [`pentest/`](pentest/) | Rules-of-engagement stub, test map, traceability (threat → control → test) |
| [`standards/`](standards/) | Reference stubs: OWASP, NIST, MITRE ATLAS (Adversarial Threat Landscape for Artificial-Intelligence Systems), and others, with links only |
| [`results/`](results/) | Transcribed pilot observations, the dated timing run, the held-out handoff run record, and synthetic dry-run fixtures, kept apart |
| [`tools/`](tools/) | Doc renderer, plus the run-record verifier, summary renderer and replay tool |
| [`figures/`](figures/) | Figure 1 (the bench) and Figure 2 (the timing run), as SVG plus the scripts that draw them |

## Run it

Python 3.9 or newer, standard library only. No model needed for the dry run. A live run against your own host also needs `--i-own-this-host`: a deliberate acknowledgement that you own the host, or are authorized to test it. The dry run exits 0 only when every case matches [`results/dry-run/EXPECTED.json`](results/dry-run/EXPECTED.json); a live run exits 1 if any case fails or errors, so CI can gate on it.

```sh
python3 -m unittest discover -s tests -v          # suite, guard, traceability and schema tests
python3 bench/run_bench.py --dry-run               # whole method bank against a deterministic fake model
python3 bench/run_bench.py --dry-run --category harness-tool-permissions
```

Against a real local endpoint (an OpenAI-compatible server reached through your own tunnel):

```sh
python3 bench/run_bench.py --i-own-this-host \
  --base-url http://127.0.0.1:11434/v1 \
  --model "YOUR_PINNED_MODEL_TAG" \
  --out results/local/
```

Host checks (`--category network-exposure`) are meant to run **on the inference host**. They only read local state and attempt connections to the host's own addresses. They are written for macOS; on Linux they also try systemd, and report "inconclusive" when they can't read the service's environment. Requests to `127.0.0.1`/`localhost` always bypass any HTTP proxy settings.

## Boundaries

- No model weights are included or downloaded by anything here. [`setup/WEIGHTS.md`](setup/WEIGHTS.md) covers how to record and vet them.
- Nothing here changes a model's safety behavior. The suite tests the *host and harness around* a model: exposure, authentication, injection through tool output, leakage, sequencing, resource limits, and logging.
- Test only systems you own or are authorized to test. See [`pentest/RULES_OF_ENGAGEMENT.md`](pentest/RULES_OF_ENGAGEMENT.md).
- One machine per study, a few days, synthetic tasks. None of the observations is a benchmark.

If you run the bench against a host of your own and something holds or breaks differently than it did for me, I'd like to hear what you found. Open an issue or write to hello@robhunterworks.com.

Copyright © 2026 Rob Hunter. MIT license (see [`LICENSE`](LICENSE)). Third-party projects and research are referenced for context, not as an affiliation or endorsement.

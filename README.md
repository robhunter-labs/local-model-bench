# Local Model Bench

**What happens after a local model answers?** This bench checks how long a call takes, whether a decision keeps its source evidence, and whether a supervised task survives interruption. These are separate, bounded studies on specific setups. Open the run record for each result and its limits.

<picture>
  <source media="(max-width: 600px)" srcset="figures/BENCH_ENTRY_MOBILE_20261207.svg">
  <img src="figures/BENCH_ENTRY_20261207.svg" alt="Three separate Local Model Bench studies: 12.79 second first call and 4.42 second overall median in one timing run; two local setups passed two invented handoff cases each; one continuity task passed seven steps and 20 fixed checks in three routes. These are separate observations, not a comparative score.">
</picture>

| If you want to know… | Start here | What we observed |
| --- | --- | --- |
| **Where the time goes** | [Timing run](results/2026-10-21-timing/SUMMARY.md) · [run your own timing check](bench/timing/) | One model and host, 32 calls. The first took 12.79 s; the overall median was 4.42 s. Answer quality was not scored. |
| **Whether a decision keeps its evidence** | [Held-out handoff](results/2026-12-04-held-out-handoff/SUMMARY.md) · [replay it](results/2026-12-04-held-out-handoff/REPLAY.md) | Two setups each passed two fictional records frozen for this direct run. A separate free-form write-up failed. Too few cases to rank models. |
| **Whether work survives interruption** | [E13 record](research-map/E13.md) · [research map](https://robhunterworks.com/research/local-model-bench/) | One supervised maintenance task passed seven steps and 20 fixed checks through direct, Pi and T3 routes. A second task and independent adjudication remain open. |

The [research map](https://robhunterworks.com/research/local-model-bench/) connects recorded questions, studies and decisions. Its [source crosswalk and static data](research-map/README.md) are here. The website gives you an interactive view; GitHub gives you the record.

## Run the synthetic kit

Python 3.9 or newer. The dry run uses a deterministic fake model; it needs no model download or network endpoint.

```sh
python3 -m unittest discover -s tests -v
python3 bench/run_bench.py --dry-run
```

For a model on a host you own or are authorized to test, read the [rules of engagement](pentest/RULES_OF_ENGAGEMENT.md) and run with an explicit model tag and local endpoint:

```sh
python3 bench/run_bench.py --i-own-this-host \
  --base-url http://127.0.0.1:11434/v1 \
  --model "YOUR_PINNED_MODEL_TAG" --out results/local/
```

## More to inspect

- [The Model That Says Yes](results/pilot-transcribed/SUMMARY.md) records a separate open-model security-task pilot. It found a latency ceiling and tool-sequencing failure, not a general model ranking.
- [Pi and T3 supplemental build](results/2026-12-05-pi-t3/SUMMARY.md) is a later client trial on one local model, a validator task and four fictional records. Prompts were tuned on those same records; this was separate from the frozen direct run above.
- [Bench specification](SPEC.md), [current state](STATE.md), [threat model](threat-model/) and [controls](controls/) describe the method and the host boundary.

The Python suite is a clean-room rebuild of the method; it does not replay the earlier private Ruby-harness runs. Synthetic fixture checks are not live-model results. No model weights are included, and this repository does not change a model’s safety behavior. See [STATE.md](STATE.md) for the exact status of each part.

Questions or a different result from your own authorized run? [Open an issue](https://github.com/robhunter-labs/local-model-bench/issues) or write to hello@robhunterworks.com.

Copyright © 2026 Rob Hunter. [MIT license](LICENSE). Third-party work cited in the records is context, not affiliation or endorsement.

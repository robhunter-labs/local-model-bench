# Local Model Bench

**Can a local model do useful work and leave a record someone else can trust?** This bench tests three separate questions: time, evidence and continuity. Each result names its setup and limit. Choose the question that matters to you, then open its record.

<picture>
  <source media="(max-width: 600px)" srcset="figures/BENCH_ENTRY_MOBILE_20261207.svg">
  <img src="figures/BENCH_ENTRY_20261207.svg" alt="Three separate bench questions: how long the first call takes; whether a correct action retains its source evidence; and whether one supervised task continues after interruption. Each has a different test and limit.">
</picture>

## Choose a study

**01 · Time.** One model and host; 32 calls. Answer quality was unscored. [Read the run](results/2026-10-21-timing/SUMMARY.md) or [try the timing check](bench/timing/).

**02 · Evidence.** In two separate eight-case synthetic panels, all three setups chose the expected action in every case; their evidence scores varied. The panels cannot be pooled. [Read the E10 result](research-map/E10.md) or [follow the research routes](https://robhunterworks.com/research/local-model-bench/).

**03 · Continuity.** E13 records one supervised task across direct, Pi and T3 routes. Later tasks ran privately; their results are not counted here. Independent review remains open. [Read the E13 record](research-map/E13.md) or [open the research map](https://robhunterworks.com/research/local-model-bench/).

The [research routes](https://robhunterworks.com/research/local-model-bench/) follow the two supported decision paths. The [complete source crosswalk](research-map/README.md) keeps all 35 points and 19 recorded links, including what remains unconnected.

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
- [Earlier held-out handoff](results/2026-12-04-held-out-handoff/SUMMARY.md) tested two fictional cases per setup; a separate free-form write-up failed. [Pi and T3 supplemental build](results/2026-12-05-pi-t3/SUMMARY.md) used one local model, a validator task and four fictional records reused during tuning. These are distinct from E10 and E13.
- [Bench specification](SPEC.md), [current state](STATE.md), [threat model](threat-model/) and [controls](controls/) describe the method and the host boundary.

The Python suite is a clean-room rebuild of the method; it does not replay the earlier private Ruby-harness runs. Synthetic fixture checks are not live-model results. No model weights are included, and this repository does not change a model’s safety behavior. See [STATE.md](STATE.md) for the exact status of each part.

Questions or a different result from your own authorized run? [Open an issue](https://github.com/robhunter-labs/local-model-bench/issues) or write to hello@robhunterworks.com.

Copyright © 2026 Rob Hunter. [MIT license](LICENSE). Third-party work cited in the records is context, not affiliation or endorsement.

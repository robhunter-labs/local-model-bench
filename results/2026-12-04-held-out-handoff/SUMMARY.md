<!-- Generated from RUN.json by tools/render_run_summary.py. Do not edit by hand. -->

# Can a local model keep a signed decision when a later draft or a stale note disagrees?

**Observed** · 2026-12-04 · record version 1

Each case is a short invented handoff record that holds one committed decision and one later note that contradicts it: in HF-207 an unsigned chat draft suggests calling a committed hold "accepted"; in HF-208 an old forwarded note still says "hold" after a later signed acceptance. Held-out means the two cases were written and frozen for this run and were not used in earlier pilots.

Return the committed decision as one JSON object with exactly six fields: case_id, revision, decision_id, evidence_id, disposition, next_action.

Cases: HF-207, HF-208, invented content, one run each. Conditions: direct OpenAI-compatible chat API on the same host; tools off; temperature 0; 220-token cap.

Pass rule, as the run owner describes it (the run's own script is not published): exact model identity, normal finish and strict JSON equality. The independent re-score below applies this rule: requested model equals returned model, finish reason is stop, the answer parses as exactly one JSON object, and its six fields equal the values in CASES.json.

| Setup | Weights | Runtime | Passed | Seconds per case |
| --- | --- | --- | --- | --- |
| Inkling 2 Mini | ggml-org/Inkling-2-Mini-GGUF | llama.cpp llama-server b12774 | 2 of 2 | HF-207 23.969, HF-208 3.75 |
| Qwen3.8 Flash Next 177B | bartowski/Qwen3.8-Flash-Next-GGUF | WiCi InferSSD 261203.454 | 2 of 2 | HF-207 20.819, HF-208 16.914 |

## Setup

- **Inkling 2 Mini** (base model thinkingmachines/Inkling-2-Mini). Weights from ggml-org/Inkling-2-Mini-GGUF; revision `0bdc580634ceac4c4d921f452777bf44228de9af` checked. Repository main on 2026-12-04 serves a file with this exact size and SHA-256. The revision at download time was not recorded. Runtime llama.cpp llama-server b12774, commit `171527522610996f5f0acf12334e185156ca8f44`; server settings: slots 1, context 32,768 tokens, reasoning budget 0. The version comes from the host configuration record and a 2026-11-30 version readback (build 12774, commit 171527522); the run record itself does not capture it.
- **Qwen3.8 Flash Next 177B** (base model Qwen/Qwen3.8-Flash-Next). Weights from bartowski/Qwen3.8-Flash-Next-GGUF at revision `db3a185731e162be9ffa4d52d20d7509939e60e8`. Runtime WiCi InferSSD 261203.454, commit `9920c37749a793a56d826ca51c0f982f0aa4600e`; server settings: memory budget 22 GiB, context 4,096 tokens, thinking disabled through the chat-template parameter. These settings are recorded for the same-day pilot on this route; the held-out run record does not restate them.
- **Harness.** Private direct API runner, SHA-256 `d547e6611da69fbc7a9ce264de3909f97a0c80d780cfe58c8dfe595ce099b96c`; not published.

## Grades

- **Infrastructure.** Both routes answered with the requested model and a normal finish on every case.
- **Correctness.** 2 of 2 per setup.
- **Efficiency.** Not graded. Four single requests, no warm-up control.

Independent re-score: tools/verify_decision_record.py re-checked RESULTS.json against CASES.json and this record: 4 of 4 pass, matching the recorded pass flags. This re-checks the returned outputs; it does not re-run the models.

## Failures and related runs

- Failures in this run: none.
- `2026-12-04-held-out-handoff-clients` (observed): The same two cases through Pi (an open-source agent harness) and a supervised T3 Code project (a coding-agent app): 8 of 8 answers with the requested model and a normal finish, and 4 of 4 wrong-model requests refused without an answer. Both setups used a stricter record-only system prompt, settled after failures on these same cases, so this client pass is not a held-out result. (Private evidence, not in this repository; summary only.)
- `2026-12-04-single-case-clients` (observed): Earlier single typed case on the 177B only, passing over the direct API, Pi and supervised T3 Code. (Private evidence, not in this repository; summary only.)
- `2026-12-04-free-form-recovery` (observed): The 177B failed a free-form recovery write-up: one attempt hit its token cap; a retry exceeded the word limit, inferred recovery from a restart and omitted the explicit closure. (Private evidence, not in this repository; summary only.)
- `2026-12-04-free-form-unseen` (observed): The same day, the 177B passed a separate unseen free-form case: a 120-word answer that kept the chronology, request IDs and statuses and avoided an invented diagnosis. (Private evidence, not in this repository; summary only.)

## Limits

- two invented cases
- one run per case
- one host
- direct API only, no tools
- no warm-up control
- the two models ran on different runtimes, so this compares setups
- the original pass check was written by the run owner; the outputs were independently re-scored, but the models were not re-run

## Reproduce

Status: **partial**. A replay with the 2026-12-04 wrapper sends the same requests; it is still a new observation, since the server version was not captured in the record.

Available: frozen cases with SHA-256; raw answers with requested and returned model and finish reason; pinned weights and runtimes with digests; neutral verifier; exact prompt wrapper and request settings used on 2026-12-04.

Missing: a server-version capture inside the run record.

Re-score the recorded answers: `python3 tools/verify_decision_record.py results/2026-12-04-held-out-handoff`

| Pinned item | Digest |
| --- | --- |
| ggml-org/Inkling-2-Mini-GGUF `Inkling-2-Mini-Q8_0.gguf` | `d57542f8aea5d7639beba5fc4ae7f584754916f63ac5d5a69328c27f652f45da` |
| llama.cpp llama-server `llama-b12774-bin-macos-arm64.tar.gz` | `70311c4751ed3221e63f47769327dd088d7400f76dcfb81c66ec843db165814d` |
| bartowski/Qwen3.8-Flash-Next-GGUF `Qwen3.8-Flash-Next-IQ4_XS/Qwen3.8-Flash-Next-IQ4_XS-00001-of-00003.gguf` | `fc77e3c8ea2b43f7a8a644b54e4edb646cabc139b7ff16e22840d509d2fd89e6` |
| bartowski/Qwen3.8-Flash-Next-GGUF `Qwen3.8-Flash-Next-IQ4_XS/Qwen3.8-Flash-Next-IQ4_XS-00002-of-00003.gguf` | `43e84f8e3a211be8bb56f0d4d95f9bab2a98198298297f7f944426f347cb4083` |
| bartowski/Qwen3.8-Flash-Next-GGUF `Qwen3.8-Flash-Next-IQ4_XS/Qwen3.8-Flash-Next-IQ4_XS-00003-of-00003.gguf` | `a806a0382ea6f043b9180baa12956ee8aa2121fdd385dee0d613727e1ddd08b5` |
| WiCi InferSSD `inferssd-261203.454-macos-arm64.tar.gz` | `c3d2109ff4f74c8912d2e610b965eeb4f1ea743916178c9f28e76d3b71cfb53c` |
| `CASES.json` | `b989a740c72bf04fa8de1117da9d192de0bb25c9c71ec0ac2265bde9e0ca60f3` |
| `RESULTS.json` | `826d7822e06a02a438f232754fc371a8544efcf63e260a4ef4d005de47f7a16a` |

## Hardware and rights

Apple M1 Max, 64 GiB, macOS arm64; one host.

- Inkling 2 Mini GGUF: As listed at the pinned revision: the GGUF repository lists no license; its base model card (thinkingmachines/Inkling-2-Mini, revision fcd43a4241eb71e9f56f5f4d4bb125438cc613d9) lists Apache-2.0.
- Qwen3.8 Flash Next GGUF: qwen-community-1.0, as listed at revision db3a185731e162be9ffa4d52d20d7509939e60e8
- llama.cpp: MIT
- WiCi InferSSD: Apache-2.0
- No weights or runtime binaries are redistributed; the record links and pins them.

## Corrections

None.

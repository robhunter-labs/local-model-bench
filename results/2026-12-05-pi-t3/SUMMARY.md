# Pi and T3 supplemental build · 5 December 2026

**Question.** With one local model and model tools disabled, what does each client preserve when it writes code and hands off a short record?

Pi CLI and supervised T3 Code used the same local Inkling 2 Mini Q8 model. Both returned byte-identical Python source for validating an opaque evidence ID. A separate consumer wrote each answer to its own file, passed 16 checks per file and refused to reapply either answer against a changed file. The code task took 7.9 seconds in Pi and 8.7 seconds in T3 on this run.

The record handoff was harder. Pi initially returned three of four exact fictional records. T3 saved a planning sentence in all four. A prompt requiring JSON and literal case and evidence IDs brought both clients to three of four; each still dropped the verb from one next action. A final retest requiring verbatim copying passed four of four for each client, and T3's saved answers matched after reopening.

**Limit.** This is one model, one setup and four fictional records reused during tuning. It does not rank the clients or establish broad reliability. For a similar check, compare saved field values with the source as well as the JSON shape, then confirm model identity after reopening.

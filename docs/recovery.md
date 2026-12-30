# RPGTranslate 1.0.0rc2 recovery guide

## Start a translation

With an existing Strata profile you can run the CLI directly. The CLI owns extraction, translation, retries, checkpointing and verification. Hermes can take the request in plain language and return the result. It has no translation work of its own.

```sh
rpgtranslate translate "/games/My Game" --concurrency 2 --max-passes 3 --stall-exit 2 --json
```

This uses two requests at a time for this run. Existing profile settings are unchanged. New profiles default to two workers. A per-job token budget always uses one. If the endpoint is busy, the CLI lowers concurrency after transient failures and restores it gradually after healthy responses.

| What you want | Command |
|---|---|
| See the current counts and any blocked export | `rpgtranslate status JOB_ID --json` |
| Continue an interrupted run | `rpgtranslate resume JOB_ID --wait` |
| Repair only pending rows | `rpgtranslate repair JOB_ID --wait --max-passes 3 --stall-exit 2 --json` |
| Stop after in-flight calls finish | `rpgtranslate cancel JOB_ID` |
| See diagnostics without excerpts | `rpgtranslate report JOB_ID --json` |
| Inspect private excerpts locally | `rpgtranslate report JOB_ID --include-source` |
| Finalize a copy with unresolved originals | `rpgtranslate export JOB_ID --on-unresolved keep-source --json` |
| Verify the published inventory | `rpgtranslate validate JOB_ID --json` |

## Understand the result

- **Complete** means every recognized row passed the data checks. Unrecognized content, natural language quality and actual gameplay still require review.
- **Partial** means the CLI retained source text for skipped rows in a verified output. Exit 5 distinguishes this from success with full recognized coverage. The report lists the skipped rows, unique count and affected locations. Neither a full nor a partial output can be overwritten. For an improved copy, create a new job with matching options to reuse verified shared rows.
- **Failed** has no published copy. The default policy is `--on-unresolved fail`. The explicit `keep-source` option also works on translate, resume and repair after the allowed attempts. It never overrides changed sources, unsafe paths, model drift, budget errors, conflicting actor comparisons or failed readback.
- **Cancelled** leaves completed rows in the private store. Installation and status checks never resume it. A detached CLI job uses `--background`. For Hermes, the terminal itself can run the waiting command in the background and notify on completion. Avoid launching a second job.

## Recovery behavior

A pass is one traversal of pending rows. New translations allow two passes by default. Resume and repair default to one. Both pass limits accept 1 through 20. The profile's retry count applies within each pass. Three consecutive batches that exhaust transient retries stop the run to avoid a prolonged outage consuming the entire queue. Once the provider recovers, request a repair. Offline export never checks the live model.

The CLI verifies the source inventory on each invocation. It reuses language detection and caches contextual translation keys using the inventory, glossary, speaker samples and request identity. An older job builds this cache on first use. The old row keys remain valid. Only a pass with pending inference needs live model verification on a pinned job. A changed endpoint or loaded model blocks new inference.

A truncated reply gets more output space when possible. Invalid JSON, ambiguous counts and duplicate IDs trigger separate requests within the retry limit. The app never guesses which unit is missing. Retry temperatures increase by 0.2 toward 0.8 without lowering a higher configured starting temperature. Usage includes truncated replies. Unanswered calls retain conservative token reservations. Set `--no-auto-tokens` on a profile for a fixed completion ceiling. A configured total token budget remains in force.

MV and MZ event dialogue without an explicit field limit can exceed the estimated profile width with a warning. Inspect such lines in the game for clipping. There is no assumption of automatic in-game wrapping. Use `translate --strict-width` for a hard limit. Fixed fields, scripts, legacy engines and explicit field limits stay strict. Feedback includes the line, measured cells, limit and its origin. Only pre-existing line markers can be redistributed. New controls, invalid encoding and broken placeholders are rejected.

## Read progress safely

The ETA uses a rolling sample by text kind. It stays blank during warm-up, slowdowns and after a job stops. A pending call with no update for over a minute also suppresses the ETA. `throughput_degraded` flags slowdowns. `error_summary` and `error_classes` are compact counts. `export_blocked_by` includes unattempted rows even if there is no corresponding error yet.

The report shows the selected model and profile. When the binding still matches, it displays the endpoint origin without a private route or credentials. Failed rows report the effective limit, class, attempts and finish reason where available. Historical errors may lack metadata. Private excerpts for new errors are limited to 160 characters and excluded from normal CLI output. Keep the job store, full reports and paths private.

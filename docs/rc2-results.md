# RPGTranslate 1.0.0rc2 verification

14 December 2026 · Private Linux release candidate

## What changed for the player

The CLI can run without an agent. For a long job, Hermes can start it once and wait for the terminal to report completion. The CLI handles retries and stops when the configured progress limits are reached. The default export policy remains strict. An explicit offline export can preserve unresolved originals and label the output partial.

## Request count

The generated MV benchmark used 5,240 unique dialogue rows, batch size 12, 384 initial completion tokens, one worker, one retry and a 16,384-token context. An in-process mock returned short valid answers. Both versions reopened their output and preserved the source manifest.

| Version | Completion requests | Rows per request |
|---|---:|---:|
| 1.0.0rc1 | 1,746 | 1,744 batches of three and two of four |
| 1.0.0rc2 | 437 | 436 batches of twelve and one of eight |

This is a 75.0% reduction in calls for this fixture. Model generation cost, timeout frequency and runtime on a whole game were outside this measurement. Run `python tools/batch_benchmark.py` in the installed environment to repeat it.

## Reusing earlier work

Two separate generated rc1 checkpoints reproduced 5,312 locations, 5,240 unique rows and 5,236 saved translations. Four dialogue rows were missing. We simulated cancellation with only one recorded error. The new repair path sent exactly the four missing rows in a single mock request. The second checkpoint exported offline with zero requests and exactly four original rows. Both copies passed inventory validation. The user's game was never used in this exercise.

## Local Qwen test

On the installed rc2 wheel, the Strata endpoint served Qwen4 35B with 262,144 context tokens. The same 24 original Japanese lines used two requests per run. Both runs completed and passed file verification. Both kept the tested name control code.

| Workers | Seconds | Input tokens | Output tokens | Width warnings |
|---:|---:|---:|---:|---:|
| 2 | 2.40 | 2,100 | 285 | 1 |
| 1 | 2.33 | 2,100 | 287 | 0 |

A separate sequential comparison used the same 24 lines, batch 12, 384 initial completion tokens, one worker, no retries and a 75-second timeout for both versions.

| Installed version | Completed | Requests | Seconds | Outcome |
|---|---:|---:|---:|---|
| 1.0.0rc1 | 21/24 | 8 | 32.36 | Blocked by unresolved units |
| 1.0.0rc2 | 24/24 | 2 | 12.19 | Verified export |

The earlier development runs took 32.71 seconds with one worker and 5.26 with two. An rc1 baseline timed out on its first request and was cancelled after two lines completed. Shared load varied. These samples do not establish a consistent concurrency speedup or a whole-game ETA. One development translation rendered a forgotten wallet as lost. Review wording and screen fit before distribution.

## Installation and integration

The same wheel was installed on the desktop and Hermes. All 24 package files matched the wheel on each host. The 89-test suite passed on both installations and on Python 3.11, 3.12, 3.13 and 3.14. Small generated data fixtures for all seven RPG Maker generations passed offline export and readback.

Hermes listed the skill as enabled. The connected skill tool returned its updated instructions. An isolated invocation of the installed Hermes terminal tool registered completion notification, translated a 13-location MZ sample in two live requests and exited successfully. Independent validation passed. The test did not use a chat channel or verify delivery of a notification to one. No external messaging or game transfer occurred.

The prior job remained cancelled with 5,236 of 5,240 unique translations saved. Its job file, cancellation marker, analysis and translation database retained their checksums. Both translator profiles were unchanged.

Full gameplay acceptance, hosted CI, visual fit, human language review and external messaging were outside this update. See the [recovery guide](recovery.md) and [earlier compatibility evidence](compatibility.md).

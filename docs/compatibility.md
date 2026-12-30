# Compatibility and benchmark report

The [desktop guide](desktop.md) covers rc4 support for authorized standard VX RGSSAD v1 folders, separate exports and file verification. See the [rc2 results](rc2-results.md) for job recovery. The sections below describe the earlier rc1 baseline.

**Private release candidate 1.0.0rc1 · 14 December 2026**

The CLI can create and re-open a translated copy for the tested data layouts. Full game playability is an open acceptance check. No private game files were used. All data from external projects stayed outside the repository.

[Machine-readable benchmark results](benchmarks.json) include timings, token counts and the isolated map-load checks.

## Engine matrix

Timing covers a local mock job with a short label per translatable row, serialization, source comparison and output validation. The database stores separate linked names. Times exclude loading an actual model. “Live” describes separate one-field Japanese fixtures sent through the installed CLI to Strata. Those fixtures have no runtime.

| Engine | External test inputs | Recognized locations | Mock seconds | Live result | Runtime evidence |
|---|---|---:|---:|---|---|
| MV | fake_mv_game, The Basement, second-arrival | 3,170 | 1.65 | Village of the Sea | Data only |
| MZ | mz-sample, finance-quest, project-brazalys | 1,636 | 0.49 | Village of the Sea | Data only |
| XP | abs-rpg-maker | 470 | 0.19 | Mina | Data only |
| VX | rmvx-ebjb-shop demo | 571 | 0.17 | Mina | Data only |
| VX Ace | rmva-layered-map-editor | 845 | 0.30 | Mina | Data only |
| 2000 | EasyRPG TestGame-2000 | 8,119 | 6.57 | Village by the Sea | Original and mock export loaded Map0030 |
| 2003 | EasyRPG TestGame-2003 | 2,928 | 2.13 | Village by the Sea | Original and mock export loaded Map0001 |
| WOLF | Generated message and picture command | 1 editable | — | Untested | Experimental map round trip only |

**11 RPG Maker inputs, 17,739 locations and 11.50 seconds** across the offline runs. All eleven source manifests were unchanged, and all eleven outputs passed inventory validation. These counts include nonverbal rows. They are not a denominator for all possible game text. The earlier reversible sweeps covered [54 RGSS files](../.planning/phases/01-engine-adapters/01-02-SUMMARY.md) and [104 LCF files](../.planning/phases/01-engine-adapters/01-03-SUMMARY.md). The [four modern project checks](modern-evidence.md) used data-only subsets. The two smaller modern fixtures came from [atomskz](https://github.com/atomskz/rpgm-ai-translator/tree/4ab3f0e/examples/mz-sample) and [MoriTranslates](https://github.com/MoriTranslates/rpgmaker-translator/tree/a9a835c/tests/fixtures/fake_mv_game).

## Live model and quality

The live model identified itself as `qwen4-35b-a3b-ud-q4_k_xl` with 131,072 context tokens. No model name is embedded in the CLI. Both hosts selected the same model using the existing Strata routes. The tests made no inference service changes.

- The installed CLI made one inference request per engine in the seven-engine calibration. Each export passed a separate `validate` call. XP, VX and Ace used the actor name ミナ. MV, MZ and both LCF versions used 海の村. All seven output strings were read back and checked. The LCF examples use CP932 and an intentionally minimal, noncanonical empty database that is left alone with a warning. The translated field is in the map tree. Timings ranged from 0.28 to 35.33 seconds under shared load. This small set cannot establish typical throughput.
- A fresh four-file MZ Harbor run took 40.54 seconds for 13 recognized locations, 12 unique rows and two requests. The model reported 1,124 input and 134 output tokens. Throughput was about 17.8 unique rows per minute. The installed background rerun made zero additional model calls. Earlier testing encountered a timeout and recovered. A private endpoint provided no per-token billing data.
- The Harbor output preserved the speaker name, both choice branches, item price, the actor control code and the broad meaning of the greeting and item description. The phrasing “Do you have any Herb?” sounds awkward. Language quality was assessed by inspection of this small fixture. There was no blind rating or professional localization review.
- The separate Tesseract test recognized “Welcome to the harbor” on a generated English PNG and produced “Bienvenue au port” in a new JSON file in 26.84 seconds including one Strata request. Fonts are checked for glyph availability in a bounded number of bundled fonts. A missing font, fallback selection, actual screen fit and bidirectional rendering still need runtime review.

## Hermes and packaging

The existing Hermes Agent 1.0.2 installation listed the native [skill](../src/rpgtranslate/hermes/SKILL.md) as enabled. The connected skill-view tool also returned it. The CLI and skill were installed from the local wheel. No gateway was restarted. The command-line gateway rejected the isolated custom-provider flags, so the live natural-language tests used the installed Hermes AIAgent runner, its native skill preloader and the terminal tool with a local Strata model.

The initial one-field run created an export using shared memory and called validate and report. It also read the synthetic title back into its local chat. The updated skill explicitly directs the agent to avoid raw game files. On a fresh 13-location Harbor job the agent invoked translate in the background, checked status, then invoked validate and report. The remote CLI used two inference requests, 1,124 input tokens and 136 output tokens. The independently checked output passed. A separate natural-language request with no skill preload triggered skill_view for rpgtranslate, submitted a cached job, checked status, validated the copy, read the report and returned the path. Another automatic invocation on an uncached fixture made two fresh inference requests and produced a validated copy. External messaging channels and other agent models remain unverified. The skill provides guidance. It cannot enforce permissions. Keep sensitive games away from cloud-connected agents.

All 61 tests passed against the installed wheel on both Linux hosts with Python 3.13 and Node.js 24 and 22 respectively. All 23 packaged files matched the local installation and source. The wheel and skill hashes matched on the remote host. Additional clean local environments passed all 61 tests on Python 3.11, 3.12 and 3.14. The repository contains [CI](../.github/workflows/ci.yml). No external workflow was run. Windows and macOS remain unverified.

## Isolated legacy runtime smoke test

[EasyRPG Player 0.8.1.1](https://easyrpg.org/player/downloads/) ran against [EasyRPG TestGame](https://github.com/EasyRPG/TestGame/tree/4bbedb73492c80b79d8290e0b06ea86875b0bdc8) with network isolation, a read-only game mount, dummy video and audio and a generated input replay. The first attempt without replay only reached the 2000 title. With replay the player logged the same map IDs on each original and copy. The tree labels changed from “Standard world test” and “Map events” to the expected mock label. The 2000 character image dimension warning and the 2003 invalid switch read appeared on originals and copies. All four timed runs were stopped by the harness after ten seconds. This checks startup, not completion or visual quality. No suitable complete, authorized runtime packages were available for the five other generations.

## Limits and reproduction

- Work with authorized loose data or plain ZIP and ZIP-compatible NW packages. No protected archive extraction, executable patching, decryption, re-signing or DRM bypass. The CLI preserves executable assets without certifying their safety. Save migration is outside scope.
- Modern plugins use recognized display fields and narrow literal script patterns. Dynamic code, arbitrary plugin implementations, custom binary features, RGSS scripts and unusual encodings may remain untranslated or require an explicit override. Inspect warnings. Handwritten interfaces and unused text in unknown formats have no guaranteed coverage.
- The actor-name check handles recognized literal assignments and comparisons. Matching source names share a translation. Script-generated aliases, linguistic ambiguity and custom logic still require gameplay checks. Cells are an estimate. Plain multiline text may be reflowed inside the existing row count. Control-rich and oversize strings are retried or blocked.
- Profile tests cover Strata plus mock HTTP. Other listed providers need their own compatibility checks. Recovery covers interruptions, simulated failed connections and separate processes. No physical reboot test was performed.
- Use `python tools/calibration.py NEW_DIRECTORY` from a source checkout with the package installed. Translate each generated subdirectory separately, passing `--encoding cp932` for 2000 and 2003. Use `tools/roundtrip.py` for offline data tests. Run `tools/smoke-legacy.sh PLAYER TESTGAME_DIRECTORY` on Linux with Bubblewrap and a trusted Player binary to reproduce the isolated startup checks. The script reports deadline termination separately.

## Desktop rc6 verification, 22 December 2026

The offline rerun covered 11 inputs across all seven RPG Maker generations. Each generated translation passed file validation with its original manifest unchanged. Isolated EasyRPG runs reached Map0030 (2000) and Map0001 (2003) in both originals and copies, with translated map labels in the copies. The original image-size and switch warnings repeated. The harness stopped each run at ten seconds. These results cover startup only.

Static extraction includes literal addText and confirm calls and tooltip fields. Computed expressions remain untouched. WOLF database pairing accepts case differences between the database and schema, with a generated round trip for ordinary text and an unchanged reference field. Unsupported commands and encrypted layouts remain outside this coverage. Language detection considers half-width kana and disregards the Japanese middle dot as evidence by itself. Explicit encoding selection remains available for ambiguous legacy input.

# MV and MZ field tests

On 14 December 2026, the installed CLI inspected four external game projects. The offline benchmark completed twice on each project. Both runs produced identical output files. **This verifies data handling only.** No game script, executable, renderer, or live language model ran.

## Inputs and results

Each project link pins the revision tested. The adjacent license links identify the upstream notices. The files column counts parsed JSON documents and the static plugin registry. Warnings count emitted messages, which can include a suppression notice for a file with more than 100 warnings.

| Project | License | Engine | Files | Units | Changed units | Dialogue | Choices | Warnings | Seconds, runs 1 / 2 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [The Basement](https://github.com/fluxrider/The_Basement/tree/0aea82564bf84299441c6b285e04977f5f11a68a) | [MIT, David Lareau](https://github.com/fluxrider/The_Basement/blob/0aea82564bf84299441c6b285e04977f5f11a68a/LICENSE) | MV | 17 | 209 | 209 | 21 | 0 | 7 | 0.16 / 0.16 |
| [second-arrival](https://github.com/jefanko/second-arrival/tree/2c78a48b642c88be7852b00e7255fa2f11fb71f9) | [MIT, jefanko](https://github.com/jefanko/second-arrival/blob/2c78a48b642c88be7852b00e7255fa2f11fb71f9/LICENSE) | MV | 36 | 2,889 | 2,876 | 522 | 26 | 550 | 1.36 / 1.32 |
| [finance-quest](https://github.com/ThiagoSchumann/finance-quest/tree/7a6ef2a0cc17ba9e327ec689fded784aceaa4e9f) | [MIT, Thiago Artur Schumann](https://github.com/ThiagoSchumann/finance-quest/blob/7a6ef2a0cc17ba9e327ec689fded784aceaa4e9f/LICENSE) | MZ | 24 | 619 | 619 | 337 | 9 | 37 | 0.20 / 0.22 |
| [project-brazalys](https://github.com/redstudiosbr/project-brazalys/tree/a0752c6b4b66cf37533e02fa5da71bd47ec20693) | [MIT, Red Studios](https://github.com/redstudiosbr/project-brazalys/blob/a0752c6b4b66cf37533e02fa5da71bd47ec20693/LICENSE) | MZ | 20 | 984 | 984 | 24 | 0 | 16 | 0.24 / 0.25 |

The scratch inputs included each repository's `LICENSE`, all `data/*.json`, the static `js/plugins.js` registry, and any MV or MZ project marker. Each downloaded file matched its upstream Git blob hash. Both inputs and exports retained the license notices outside this repository. The test excluded engine scripts, plugin implementations, art, audio, fonts, and binaries. No rights to third-party assets or runtimes are assumed.

## Checks

1. Run `rpgtranslate --json inspect GAME_DIRECTORY` on each data tree. All 97 documents were recognized as UTF-8. The scanner reported unknown plugin settings, disabled plugins, custom note metadata, comments and script commands.
2. From the source checkout, run `PYTHONPATH=src python3 tools/roundtrip.py NEW_OUTPUT_DIRECTORY GAME_DIRECTORY ...` with the project environment active. Repeat with a different empty destination. The benchmark uses a short fixed response plus protected markers and forces the source and target options. Timings cover the local job and validation with a mock provider. They cannot predict model throughput.
3. Both runs verified unchanged source manifests and validated exported inventories. Additional readback compared the original and exported unit keys, kinds, and ordered control sequences. Empty renders matched the bytes of every input and output document. All 4,701 units retained their keys. The mock changed 4,688 units. The remaining 13 had no alphabetic text after removing controls.
4. A separate JSON comparison verified object key order, list lengths, and all non-string values. It found 4,723 changed string fields, including all 35 paired branch labels. The 35 branch indices remained intact.

## Limits

During these runs, whole-project sampling detected English for second-arrival, which [the author describes as Indonesian](https://github.com/jefanko/second-arrival). Sampling its 522 dialogue units returned Indonesian. For project-brazalys the whole-project sample returned Portuguese and the 24 dialogue units returned English. A single language guess can misrepresent a multilingual project. Check the source setting before translation.

The benchmark covers recognized text locations in these four data trees. It does not measure completeness of custom plugin coverage, linguistic quality, font support, line fit or playability.

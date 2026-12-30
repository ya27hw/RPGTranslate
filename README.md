# RPGTranslate 1.0.0rc14

**New in rc14** — [Dialogue and combat context](docs/translation-fidelity.md) helps the translator handle changing forms of address, ranked move names and battle messages. Review possible changes in tone or meaning in the editor or the CLI.

[Two portable agent skills](docs/agent-skills.md) help you run translation jobs and review the result against the source. Preview installation with `rpgtranslate install-skills "$HOME/.agents/skills" --dry-run`. Translation instructions now distinguish blunt, playful and clinical speech. MV battle messages get a space after the name where needed.

[Automatic speed and recovery](docs/automatic-speed.md) work with OpenAI-compatible APIs and Astra 6.3 through the signed-in Codex CLI. The translator can run independent scenes in parallel, wait for a provider reset and resume interrupted desktop translations at Linux login.

RPG Maker MV and MZ imports recognize additional speaker and menu labels, check typed names and reuse consistent terminology. See [localization checks](docs/mv-localization.md) for supported plugins, existing drafts and export behavior.

**Desktop editor** — Run `./install-desktop.sh` and open RPGTranslate from the applications menu. Start with the [desktop guide](docs/desktop.md). You can edit by hand and export offline. The CLI and desktop keep separate drafts.

Edit while a fill is running, follow live file counts or translate a selection. Click a line’s status or **•••** to see actions. **F6** translates that line. **Fill missing** covers the whole project. Closing the window keeps an active translation running. Reopen the app for progress or use **Stop** or **File → Quit** to end the run.

For a standard VX game, choose **Open folder** on the directory containing `Game.rgss2a`. Use **Export copy** to create a separate folder and **Verify copy** to compare it with the current draft.

Translate recognized RPG Maker game text into a **new directory** through your chosen provider. The Linux CLI works independently of Hermes. The [native skill](src/rpgtranslate/hermes/SKILL.md) lets Hermes run the same commands.

This release candidate has data-level tests across seven generations. Some deployed formats and runtime behavior remain unverified. Read [compatibility and benchmarks](docs/compatibility.md) before using an export.

## Translate a game

With a configured Strata profile, run one command. It creates a separate copy, verifies it and reports the output path. Your terminal can do this without a running agent.

```sh
rpgtranslate translate "/games/My Game"
```

The default target is English. The second pass only handles unresolved rows. Add `--concurrency 2` to allow up to two simultaneous batches for this run. Use `--background --json` for a detached job ID. CLI jobs need an explicit `resume JOB_ID` after a reboot. Alternatively, ask Hermes to translate the game. The [native skill](src/rpgtranslate/hermes/SKILL.md) uses terminal completion notifications.

### Recover an existing job

```sh
rpgtranslate status JOB_ID --json
rpgtranslate repair JOB_ID --wait --max-passes 3 --stall-exit 2 --json
```

A repair only submits pending rows and stops after the requested passes or consecutive passes without progress. The result includes counts before and after, the change in recorded errors, and attempts per submitted row for this invocation. An old cancelled job may have more unresolved rows than recorded errors. No action runs automatically on installation.

If you accept retaining untranslated originals, you can publish a partial copy from existing saved rows with **no model calls**. This is a separate decision. Use it only if you want to finalize this ID.

```sh
rpgtranslate export JOB_ID --on-unresolved keep-source --json
rpgtranslate validate JOB_ID --json
```

A partial export reports `partial` and exit code 5. The original game is unchanged. Each skipped row appears in `report`. The CLI never promotes fallback text to shared memory. A published copy is immutable. For a later improved export, start a new job on the same source with the same profile, style and languages to reuse verified translations. See [recovery options and verification](docs/recovery.md).

## Install or update

Use a trusted local release folder. Linux needs Python 3.11+ with venv and pip, or uv. Install Node.js 18+ for 2000/2003. Image sidecars require Tesseract with the correct source-language pack. The installer downloads Python dependencies if missing. No inference server is installed.

```sh
sha256sum -c SHA256SUMS
./install.sh ./rpgtranslate-*.whl
export PATH="$HOME/.local/bin:$PATH"
rpgtranslate --version
```

Rerun the installer with a newer wheel to update. It creates a new environment under `~/.local/opt/rpgtranslate`, checks the CLI and switches the symlink in `~/.local/bin`. It refuses to overwrite an unmanaged command. Keep the prior environment for rollback and any running jobs. To roll back, point the symlink at its previous `bin/rpgtranslate`. Finish active jobs before switching versions. Profiles and job memory are separate. For development, run `uv venv` and `uv pip install -e .` then activate `.venv`. Use `uv build` for the wheel and source distribution.

## First-time setup

Configure the game-text destination explicitly. Use your existing trusted Strata API root including `/v1`. The examples assume `STRATA_URL` is set in the shell. If your endpoint requires a bearer key, use `--key-env STRATA_API_KEY` and supply that environment variable privately. With an existing authenticated bridge, use its URL and omit the key option.

```sh
rpgtranslate configure --profile strata --url "$STRATA_URL" --timeout 450
rpgtranslate models --profile strata
rpgtranslate doctor --profile strata --json
rpgtranslate find "/games/authorized"
rpgtranslate inspect "/games/authorized/My Game" --json
rpgtranslate translate "/games/authorized/My Game" --target en --profile strata --background --json
```

Use the returned ID in place of `JOB_ID`. A foreground translation blocks until complete or stopped. The output defaults to a sibling directory containing the target and job ID. An explicit `--output` must name a new path outside the source with an existing parent. ZIP and plain ZIP-format `.nw` inputs become unpacked directory copies. Never run an untrusted export.

```sh
rpgtranslate jobs --json
rpgtranslate status JOB_ID --json
rpgtranslate report JOB_ID --json
rpgtranslate validate JOB_ID --json
```

`cancel JOB_ID` requests a stop at the next checkpoint. In-flight calls can finish first. Use `resume JOB_ID` after a reboot, interruption or cancellation. Use `repair JOB_ID` after addressing a failure such as a provider outage, budget shortage or invalid reply. Both accept `--background`. Repeated validation failures need investigation. A changed input, endpoint or model requires restoring the original configuration or starting a new job. Completed outputs are immutable to the CLI. Make a new export after tampering. `--fresh` ignores shared memory for a new job. Resume still uses its own validated rows.

`detect PATH` identifies the layout. `inspect PATH` lists recognized categories and exclusions. For ambiguous inputs use `translate PATH --source ja --target en --style 'natural, keep honorifics'` and optionally `--encoding cp932` for compatible binary formats. Language detection favors dialogue and can misclassify short or mixed material. Use `ocr image.png --ocr-lang jpn --source ja --target en --profile strata` for a separate translated JSON sidecar. Rerun with the same options to continue a failed OCR pass. No image pixels change.

## Providers and spending

**Codex · Astra 6.3** requires the Codex CLI signed in with ChatGPT. Choose an unused profile name. This sends translation text and context to OpenAI and uses your ChatGPT allowance. Codex profiles reject API keys and positive token budgets. See [automatic speed and recovery](docs/automatic-speed.md) for limits and setup.

```sh
rpgtranslate configure --profile astra --adapter codex --adaptive --concurrency 4
rpgtranslate doctor --profile astra
rpgtranslate translate "/games/My Game" --profile astra
```

**API profiles** use GET `/models` and POST `/chat/completions` relative to the selected root. Automatic selection requires exactly one loaded model or a single candidate. Set `--model "$MODEL_ID"` from discovery when several exist. An explicit ID also works when discovery returns HTTP 404 or 405. Clear it with `--model ''`. Doctor checks discovery and local dependencies. Only a translation exercises inference. The CLI asks for a JSON object keyed by batch ID. It also reads exact-length arrays from compatible providers and needs no structured-output extension. Providers must accept the chat fields used by the selected model. No redirects, ambient proxies or alternate providers are used.

These examples assume the listed ports and scheme. Adjust them to the configured service. Configuring a cloud profile does not select it for translation. Selecting it sends text, surrounding lines, speaker samples and relevant glossary terms to that endpoint.

```sh
rpgtranslate configure --profile strata --url "$STRATA_URL" --key-env STRATA_API_KEY
rpgtranslate configure --profile studio --url http://127.0.0.1:1234/v1
rpgtranslate configure --profile studio --adaptive --concurrency 4
rpgtranslate configure --profile ollama --url http://127.0.0.1:11434/v1
rpgtranslate configure --profile llama --url http://127.0.0.1:8080/v1
rpgtranslate configure --profile vllm --url http://127.0.0.1:8000/v1
rpgtranslate configure --profile openai --url https://api.openai.com/v1 --key-env OPENAI_API_KEY
rpgtranslate configure --profile router --url https://openrouter.ai/api/v1 --key-env OPENROUTER_API_KEY
rpgtranslate configure --profile deepseek --url https://api.deepseek.com/v1 --key-env DEEPSEEK_API_KEY
rpgtranslate profiles
```

Changing a profile URL resets its other options. The optional `--strata-profile PATH` reads the local instance JSON and its source configuration at request time. It requires loopback and excludes `--key-env`. Use `--disable-thinking` only with servers that accept the chat template extension. Use `--no-disable-thinking` to clear it.

```sh
rpgtranslate configure --profile strata --context 8192 --batch 8 --concurrency 1 \
  --temperature 0.2 --max-tokens 1024 --timeout 450 --retries 3 --backoff 1 \
  --width 52 --token-budget 100000
```

Context is capped by advertised capacity. Zero uses discovery with an 8192 fallback. The pipeline reserves prompt and completion space. Auto-sizing grows the initial `--max-tokens` value for large batches and truncation. Configure `--no-auto-tokens` to make the value a fixed ceiling. Existing profiles inherit auto-sizing without being rewritten. A positive per-job token budget serializes requests. Zero disables this ceiling. Unanswered requests keep an estimated reservation under `uncertain_tokens` across retries and restarts. `--input-price` and `--output-price` are USD per million tokens. Cost is null without both prices and excludes unknown charges. Provider tokenization, hidden reasoning, network failures and server billing can differ from these estimates. Use a provider-side spending limit for hard financial controls.

## Hermes

Run `./install.sh ./rpgtranslate-*.whl --hermes` on the existing Hermes host under the agent account. Configure its CLI with that host's reachable, authorized Strata URL. Confirm `hermes skills list` includes `rpgtranslate` and run `~/.local/bin/rpgtranslate doctor --json` there. The skill lives in `$HERMES_HOME/skills/rpgtranslate`, defaulting to `~/.hermes/skills/rpgtranslate`. The path must be visible to the agent's terminal on that host. No game transfer, network listener or new tunnel is provided.

> Translate the game in /games/authorized/My Game into English using Strata. Validate the result and give me the output path.

The skill asks Hermes to orchestrate the CLI and keep dialogue out of chat. Agent behavior depends on the model and tool permissions. Use a local agent model for private material. See [test evidence and privacy caveats](docs/compatibility.md).

## Operations and testing

- `--json` emits one object. Exit codes are 0 for success or submission, 2 for invalid requests or operational errors, 3 for failed jobs, 4 for cancellation and 5 for a partial export. Inspect detached jobs with `status`. Reports include counts for recognized locations, unique rows, unchanged text, warnings, errors, usage and fonts. A successful export may still have coverage warnings.
- State defaults to `~/.local/share/rpgtranslate`. Set `RPGTRANSLATE_HOME` to an owner-only directory outside all games. It contains profile metadata, original paths, private game text in analysis and memory, SQLite checkpoints and expected manifests. It is not encrypted. Never commit or share it. A hard kill can leave an unpublished hidden staging directory next to the destination.
- Keep inputs static during jobs. The CLI declines links, special files, unsafe archive paths and ambiguous roots. It does not remove scripts or sanitize game executables. Use isolated runtimes for separate play tests. Review warnings and verify font selection, clipping, controls and game logic manually before distribution.
- Run `python -m unittest discover -s tests` in the installed environment. Generate your own fixture with `python tools/sample.py /tmp/Harbor`. Run `python tools/roundtrip.py /tmp/new-exports /tmp/Harbor` for an offline structural test. Test output is artificial. See [legacy build instructions](src/rpgtranslate/lcf/README.md) and [MV/MZ field tests](docs/modern-evidence.md).
- New adapters register in `games.ADAPTERS` and implement `parse(path, engine, encoding)` returning a `Document` with stable `Unit` locators, a data-only renderer and explicit warnings. Add detection, file filters, round-trip tests and an independent runtime check.
- The bundled [rpgrt notice](src/rpgtranslate/lcf/NOTICE.txt) and [WOLF license](src/rpgtranslate/WOLF-LICENSE.txt) cover reused components. No engine runtime, game data, API credentials or inference weights are distributed.

## Play translated copy

Choose Play translated copy and select a new output folder. The editor checks the export and asks before launching a native Linux executable or using Wine for Game.exe or RPG_RT.exe. Subsequent clicks check the remembered copy again. If saves or edits changed it, choose a fresh folder to preserve the previous copy. Wine compatibility varies by game.

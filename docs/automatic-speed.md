# Automatic speed and recovery

RPGTranslate 1.0.0rc12 can adjust parallel requests on any supported translation profile. A higher cap can increase usage without improving speed.

## Choose a profile

In the [desktop editor](desktop.md), choose a connection under **Provider** and click **Use provider**. Open **Tools → Translation settings…**, select **Automatic — adapt to the provider**, set **Maximum parallel requests** and click **Apply**. These overrides last for this session.

For the CLI, choose one example and replace `NAME` with an unused profile name. Changing adapters resets the profile.

**Codex · Astra 6.3** requires the Codex CLI signed in with ChatGPT. Translation sends project text and context to OpenAI and uses your ChatGPT allowance. The adapter only uses Astra 6.3. It rejects API key configuration and positive `--token-budget` values because Codex cannot enforce a hard cap. `doctor` checks sign-in without translating.

```sh
rpgtranslate configure --profile NAME --adapter codex --adaptive --concurrency 4
rpgtranslate doctor --profile NAME
```

**OpenAI-compatible API** profiles use the root you supply in `API_URL`. If needed, add `--key-env TRANSLATION_API_KEY` and set that environment variable privately. A positive token budget allows one active request and reserves estimated usage for unanswered calls. Use provider-side limits for financial controls.

```sh
rpgtranslate configure --profile NAME --adapter api --url "$API_URL" --adaptive --concurrency 4
rpgtranslate doctor --profile NAME
```

Start a CLI job and substitute its ID for `JOB_ID`.

```sh
rpgtranslate translate "/games/My Game" --profile NAME --background --json
rpgtranslate status JOB_ID --json
```

Use `--concurrency 2` on `translate`, `resume` or `repair` for a one-time cap. To save a manual limit, run `rpgtranslate configure --profile NAME --no-adaptive --concurrency 2`. Limits range from 1 to 32. Manual mode still backs off on provider errors.

## How speed changes

Automatic mode starts with one request and tests one extra request at a time. It keeps a higher setting only when validated lines saved per minute consistently improve. Slowdowns, frequent validation failures or provider errors can lower the limit. See **Details** for timings and retry counts.

The glossary finishes first. Independent scenes can overlap. A continuation waits for earlier lines in its scene and any repairs. Short jobs and long single scenes may never reach the cap. Manual edits take precedence over late replies.

## Provider limits

- **Known reset time** — The run saves the deadline and waits, even across restarts. Once due, it rechecks the connection identity and starts with one request.
- **Temporary throttling without a reset time** — Requests back off within the retry limit. Persistent failures can leave rows unresolved or stop the run.
- **Exhausted quota without a reset or failed identity checks** — The run needs attention. Check the original profile, model and login. RPGTranslate never switches providers automatically.

## Background and recovery

**Desktop.** Close the window to keep translating. Launch the app again to see the active run. **Pause** lets existing requests finish. **Stop** or **File → Quit** ends the run and keeps saved lines. A disconnected request may still consume provider usage.

On Linux, `./install-desktop.sh` adds a managed XDG entry at `$XDG_CONFIG_HOME/autostart/rpgtranslate-recovery.desktop` (normally under `~/.config/autostart/`). It runs `rpgtranslate-gui --recover` at desktop sign-in. Standalone pip installations skip this step. To opt out, disable **RPGTranslate recovery** in startup settings or set `Hidden=true` in the entry.

Only interrupted desktop translations marked running qualify. Paused or stopped work stays inactive. Recovery checks the project, selection, prompt, settings and credentials. Keep the state directory, game path and login or API key variable available at sign-in. If these checks fail, reopen the draft and review the connection.

**CLI.** Desktop login recovery leaves CLI jobs alone. After a reboot or interruption, run `rpgtranslate resume JOB_ID --wait`. Use [repair](recovery.md) for unresolved rows.

**Uncertain requests.** A crash may interrupt a request the provider already received. Recovery retries those rows automatically once, which can consume usage twice. A second interruption during that retry leaves the rows for review.

## What was measured for rc12

A live Astra 6.3 comparison used 96 generated Japanese dialogue lines in independent scenes, a fixed character name and item term, and two batches of 48. The order alternated over three paired trials. Times include validation, the review CSV, export and file verification.

| Parallel limit in manual mode | Median elapsed | Validated dialogue lines per minute |
| --- | ---: | ---: |
| 1 | 38.67 s | 149 |
| 2 | 19.91 s | 289 |

Both settings saved every row without a retry. All quantities, actor references and fixed terms survived. The same four time-format advisories appeared in each run. A separate trial without saved terms showed inconsistent spelling of a name. Check the glossary and review the result in the game.

In one separate end-to-end comparison with 12 batches of eight, automatic mode with a cap of two took 77.73 seconds, starting at one and reaching two after 32 lines. One fixed request took 110.25 seconds. Both exports verified. These short workloads cannot predict a full game's speed. Higher Astra limits, local servers and other compatible APIs still need live measurement. The offline tests simulate throttling, overload, recovery and changes in reply quality.

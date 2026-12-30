# RPGTranslate agent quick start

Use **rpgtranslate** to inspect a project, run the command-line tool and verify a separate export. Use **rpgtranslate-review** to check meaning, tone and speaker voice without changing the files.

The agent manages the job. **The RPGTranslate profile chooses which provider receives the text.** An agent can run on one model and request translations from another.

## Install the two skills

For local jobs, install RPGTranslate on the machine where the agent runs commands. Give it access to the project and a separate output location. Run `rpgtranslate --version` and `rpgtranslate install-skills --help` in that environment. If the command is missing, update the CLI first.

| Agent | Where to install | Example request |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` for your account. [Claude Code skills](https://code.claude.com/docs/en/skills) | `/rpgtranslate Inspect the selected project and list exclusions. Stop before translation.` |
| Pi | `~/.agents/skills` for shared user skills. [Pi skills](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | `/skill:rpgtranslate Check my existing job and explain any delay. Do not start another job.` |
| Codex | `~/.agents/skills`, shared with Pi. [Codex skill workflows](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex) | `Use $rpgtranslate-review to compare the two versions of this scene. Check who is speaking and what each choice changes.` |
| Antigravity | `~/.gemini/config/skills` for global skills. [Antigravity skills](https://antigravity.google/docs/skills/) | `Use rpgtranslate to list configured profiles. Leave every provider unchanged.` |
| ChatGPT | Upload each skill separately if Skills is available to your account. [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) | `Use rpgtranslate-review on the attached bilingual CSV. Separate clear errors from stylistic choices.` |

**Local agents.** Set `SKILLS` to the directory from the table. Install once if Pi and Codex share the same directory.

```sh
SKILLS="$HOME/.agents/skills"
rpgtranslate install-skills "$SKILLS" --dry-run --json
rpgtranslate install-skills "$SKILLS" --json
```

Open a fresh agent session and check that both skills appear. To preview an upgrade, run `rpgtranslate install-skills "$SKILLS" --replace --dry-run --json`. Remove `--dry-run` to apply it. The installer checks its receipt and both installed files. It protects edits, unrelated skills and symlinks.

**ChatGPT.** Use the two portable archives `rpgtranslate.zip` and `rpgtranslate-review.zip`. Each contains one skill. [Building skills](https://learn.chatgpt.com/docs/build-skills) Uploading instructions gives ChatGPT no direct access to your computer or CLI. For a review, attach only the material you authorize it to read. In the desktop editor, **File → Export review CSV** produces a bilingual file. For a local job without terminal access, ask ChatGPT for commands to run locally.

## Choose a provider

Start with `rpgtranslate profiles --json` and `rpgtranslate jobs --json`. Check the desktop separately for active drafts. Reuse an approved profile when possible. If the requested model is missing, stop and report it. Leave model downloads, server restarts and provider changes to explicit requests.

**If Strata is busy**, wait or choose a separate approved provider for a new job. Strata hosts the model. An agent sharing that server competes for the same capacity even with `--concurrency 1`. A second profile pointing at the same server still shares that capacity.

For a new profile, pick **one** example below and use an unused name. Supply the API root, including `/v1` where appropriate, and the exact model ID from the provider. Pass only an environment variable's name to `--key-env`. Keep keys in a private credential store or the process environment. Never paste a key into chat, a URL or a command.

**Existing local Strata server** with a bearer token supplied through `STRATA_API_KEY`. Omit `--key-env STRATA_API_KEY` if the authorized endpoint needs no key.

```sh
rpgtranslate configure --profile local-translation --adapter api \
  --url "$STRATA_URL" --model "$MODEL_ID" --key-env STRATA_API_KEY --concurrency 1
```

**Approved cloud API** compatible with OpenAI chat completions. The example limits each job to an estimated 100,000 tokens and one active request. Use the provider's billing controls for a hard spending limit.

```sh
rpgtranslate configure --profile cloud-translation --adapter api \
  --url "$API_URL" --model "$MODEL_ID" --key-env TRANSLATION_API_KEY --token-budget 100000
```

**Astra 6.3** uses the Codex CLI signed in with ChatGPT. This sends text and context to OpenAI and uses your ChatGPT allowance. The adapter rejects API keys and positive token budgets.

```sh
rpgtranslate configure --profile astra --adapter codex --adaptive --concurrency 2
```

## Start and verify one job

Set `PROFILE` to the chosen profile name, `GAME` to the source path and `OUTPUT` to a new path outside the source with an existing parent. Inspect first. When authorized, `doctor` checks discovery or sign-in. Only translation tests the model's replies.

```sh
rpgtranslate inspect "$GAME" --json
rpgtranslate doctor --profile "$PROFILE" --json
```

After confirming the model and destination, ask the agent to run the job. For example, “Translate the selected project into English with the local-translation profile. Use one worker. Preserve the original files and give me the job ID.”

```sh
rpgtranslate translate "$GAME" --profile "$PROFILE" --target en \
  --output "$OUTPUT" --concurrency 1 --background --json
```

Set `ID` to the returned job ID. Submission only confirms queuing. Use `status` for progress, `report` for warnings and `validate` after publication.

```sh
rpgtranslate status "$ID" --json
rpgtranslate report "$ID" --json
rpgtranslate validate "$ID" --json
```

An interrupted CLI job can resume with `rpgtranslate resume "$ID" --wait --json`. Use `rpgtranslate repair "$ID" --wait --json` for unresolved lines after investigating the cause. Both retain the original connection. Keep reports private. File verification still leaves language quality and gameplay to check.

## What the checks cover

The operator and reviewer are portable instruction files. The installer checks the packaged contents and detects local changes. It cannot guarantee that a particular agent version will load the skills. The shared translation prompt asks for the original intensity, perspective and form of address. Existing translations remain unchanged until edited or retranslated. Review source pairs in context before accepting changes.

In standard MV battles, the engine appends some skill and state messages directly to a character name. The exporter now supplies a missing space for those translated fragments in supported languages that use word spaces. Check one attack and one status change in game if a plugin changes how the battle log works.

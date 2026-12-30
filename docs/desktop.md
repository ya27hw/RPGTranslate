# Desktop editor

Run `./install-desktop.sh` on Linux with Python 3.11 or newer and venv plus pip, or uv. Open RPGTranslate from the applications menu. The installer keeps the command-line tool separate. To install the desktop extra into an active virtual environment instead, use `python -m pip install '.[desktop]'` and run `rpgtranslate-gui`.

**Closing the window keeps a translation running.** Launch RPGTranslate again to see progress. **Stop** ends this run. **File → Quit** (Ctrl+Q) ends the run and exits. The desktop installer also sets up [recovery at Linux login](automatic-speed.md#background-and-recovery).

## Edit and resume

Select the original and target languages before opening a folder or a plain ZIP or NW archive. Leave automatic detection on if you are unsure. Verify the language pair in the editor. Reopen the same unchanged input at the same path with the same language pair to resume. The eight most recent paths and language pairs are kept locally. Double-click a recent project to reopen it. **Clear list** removes that history and keeps the drafts.

For an authorized **RPG Maker VX** game with a standard `Game.rgss2a`, use **Open folder** and select the folder containing the archive and launcher. The app reads Data and Graphics in a private temporary directory. The exported copy has loose files in place of the archive so the runtime can load the edits. The source archive stays in place. Multiple archives, conflicting loose game data and custom layouts are rejected.

Each row shows its original wording, translation and status. Select a file on the left or use **Ctrl+F** to search. Linked references share one edit. **Copy original** helps keep placeholders, codes and line breaks in order. Use **Revert** to undo an unsaved change. Press **Ctrl+S** to save, or **Ctrl+Enter** to save and advance. Selecting a new line also saves a valid edit. Clear the translation and save to mark a line missing.

The file list shows saved lines out of the total for each file. Each linked line counts once per file. Search by original, translation, speaker, context or file, then press **F4** to save and jump to the next missing line in the results. **Reset** returns to all rows. The **View** menu remembers larger text, compact rows and optional speaker and type columns on this device.

## Working in the table

Drag the pane dividers to resize the file browser and the two text editors. Click **Missing**, **Translated** or **Review** to filter the current file and search. The sidebar counts always cover the project. **Review** includes manual marks, possible width problems and rejected replies. A marked line may also be missing or translated. Use **View** for glossary entries or text identical to its original. The width counter shows the widest line in display cells.

Click the status or **•••** in a row, right-click a row or use **Options** beside the editor. **References** lists everywhere a change will be applied. Hold Ctrl or Shift to select several lines.

| Action | Shortcut |
| --- | --- |
| Go to line number | Ctrl+G |
| Next or previous missing line | F4 or Shift+F4 |
| Mark or unmark for review | Ctrl+M |
| Find and replace in saved results | Ctrl+H |
| Undo the last saved edit or replacement batch | Ctrl+Alt+Z |
| Translate this line, including a confirmed replacement | F6 |
| Fill missing in selected rows | Shift+F6 |
| Fill missing in filtered results | Ctrl+F6 |
| Fill missing in the whole project | F8 |
| Pause or resume | F9 |
| Stop this run | Shift+F8 |

Find and replace is literal and restricted to saved translations in the results. The editor validates all changes and shows examples before saving them together. A failed validation leaves every row untouched. Undo is one level and lasts until the next saved edit, translation run or project close.

## Optional model

Choose **Provider** and select a saved profile or create a connection. **Use provider** selects the connection and saves a new profile locally.

- For **Codex · Astra 6.3**, install the Codex CLI and sign in with ChatGPT. **Check sign-in** checks the login without sending project text. Translation sends text and context to OpenAI and uses your ChatGPT allowance. This option requires ChatGPT sign-in and cannot enforce a hard token budget.
- For **New connection**, enter a name and the base URL of an OpenAI-compatible service. If it needs a key, set an environment variable before launching the app and enter only the variable name. Never put credentials in a URL. Choose **Find models** to request a list, type a model ID, or leave the field empty for automatic selection when the server has one clear choice.

**No models listed** means the provider returned no usable IDs. **No model loaded** means it explicitly reported that none of the listed models are loaded. In either case the editor sends no project text. Click **Find models** again when the provider is ready, or choose **Cancel** to keep editing offline. If your saved model is unavailable, the editor waits for your choice before using a different one. Saved profiles stay unchanged.

**Fill missing** works across the entire project, including hidden rows. Check the destination before you confirm. The provider receives source lines, nearby text, speaker samples and glossary entries. A local proxy may forward them. Remote services may charge you. Use HTTPS for remote connections. A fill leaves the table, search, filters and manual edits available. The app saves each validated batch. Manual edits take precedence over late replies. Export, verification, project switching and a second run wait for the current run to finish.

**Pause** stops new batches and lets active requests finish. Press **F9** to resume. **Stop** disconnects this run or ends its local Codex requests and discards late replies. It never stops a shared server. Connection setup can take longer to return and the provider may keep working or charging after a disconnect. Run **Fill missing** again to retry missing lines.

## Translation speed

Choose **Tools → Translation settings…**. Under **Translation speed**, choose **Automatic — adapt to the provider** to start with one request and test higher speeds, or **Manual — use the selected limit** to start at your chosen cap. Use **Maximum parallel requests** for the cap and **Lines per request** for batch size. Zero uses the saved profile. Choose **Apply** to use these speed settings for this session. A positive API token budget always limits the run to one active request.

The glossary finishes first. Independent scenes can overlap. When a scene spans several requests, each part waits for the previous part and its repairs. Automatic mode measures validated lines saved per minute, so adding more requests only helps when the provider and project can use them.

The lower bar shows the current run and the sidebar shows project completion. Click **Details** to inspect active connections, retries, the reason for a speed change and time spent preparing, requesting, checking and saving. The times can overlap. Lines per minute includes requests, retries, checks and writes. Decode speed appears when the provider reports it. ETA appears after enough dialogue samples and can disappear when throughput falls. If the provider gives a reset time, the editor shows a countdown and retries automatically. See [limits and recovery](automatic-speed.md#provider-limits) if a run needs attention.

For a local Strata instance profile, shared activity monitoring begins only after a translation request starts. After a stop or failure, it checks the read-only telemetry endpoint for up to three minutes while the server is busy. **No model loaded**, **Idle** and **Strata activity unavailable** describe different provider states. Other applications can keep the server busy. An idle engine and GPU usage are separate measurements. The monitor sends no inference requests.

For a manual local Strata profile set to one request, whole-project **Fill missing** offers **Allow two parallel requests to Strata** when multiple lines are missing and no token budget or explicit session cap applies. It starts checked. The editor remembers your choice for that profile when you confirm. Clear it to run one batch at a time. This leaves the saved provider profile, CLI, selected rows and individual translations unchanged.

## Export

Check **Scan notes** for exclusions. **Review** flags provider failures or possible line overflow. Select **Export copy** and enter a new folder name outside the source. If lines are missing, the editor asks before retaining their original wording. Each export is a separate copy. File checks cover recognized data, while font selection, clipping and gameplay require manual testing. Only use projects you have permission to edit. An exported folder can still contain executable files from the input.

### Check a patch

Exporting reads the edited text back and checks the published files. To check again later, reopen the original with the same languages, click **Verify copy** and select the exported folder. The app compares all files with the output expected from your current draft, without running the game or contacting a provider.

- **Patch verified** means at least one line changed, no editable lines are missing and the files match.
- **Partial patch verified** means the saved edits match and missing lines kept their original text.
- **No text changes detected** means the files still match the original data, even if you saved identical lines.
- **Copy does not match this draft** lists examples of differences. An older draft, an added save or a damaged file can cause this. Keep any saves and export to a fresh folder to compare.

Drafts live under `drafts/` inside the local state directory. They include private text and are separate from completed command-line jobs and shared translation memory. Keep this directory private.

## Review and reset a draft

Choose **File → Export review CSV…** while idle. This saves the current valid edit and exports every detected occurrence across filters, including linked, missing and skipped text. For Astra, parse the UTF-8 CSV with a CSV reader so quoted newlines survive. Compare original and translated text, placeholders, control codes and line breaks by file and location. A blank translation means no replacement. Status records coverage, not correctness. Import columns as plain text in spreadsheets because game strings may resemble formulas.

Choose **Edit → Reset all translations…** to clear the current language draft, including errors and unsaved typing. Cancel is the default. Confirmation cannot be undone. Flags, original files, previously exported copies and separate CLI jobs remain intact. A CSV is a review report and cannot restore a draft.

### Review after translation

The Review filter and CSV issue column flag changed numbers, unusually short or long prose and repeated phrases. These are clues for a reader. Legitimate translations can trigger them. They never replace an edit or block export. Check pronouns, speaker intent, omissions and natural phrasing against the original scene.

Stop closes this run's local connections and ignores late replies. A shared server may continue processing. The client cannot confirm cancellation from overall activity.

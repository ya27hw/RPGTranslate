# Desktop editor

Run `sh install-desktop.sh` on Linux with Python 3.11 or newer and venv plus pip, or uv. Open RPGTranslate from the applications menu. The installer keeps the command-line tool separate. To install the desktop extra into an active virtual environment instead, use `python -m pip install '.[desktop]'` and run `rpgtranslate-gui`.

## Edit and resume

Select the original and target languages before opening a folder or a plain ZIP or NW archive. Leave automatic detection on if you are unsure. Verify the language pair in the editor. Reopen the same unchanged input at the same path with the same language pair to resume.

Each row shows its original wording, translation and status. Select a file on the left or use **Ctrl+F** to search. Linked references share one edit. **Copy original** helps keep placeholders, codes and line breaks in order. Use **Revert** to undo an unsaved change. Press **Ctrl+S** to save, or **Ctrl+Enter** to save and advance. Selecting a new line also saves a valid edit. Clear the translation and save to mark a line missing.

## Optional model

Choose **Set up provider** and use a saved profile or enter a new name and the base URL of an OpenAI-compatible service. If it needs a key, set an environment variable before launching the app and enter only the variable name. Never put credentials in a URL. Choose **Find models** to request a list, type a model ID, or leave the field empty for automatic selection when the server has one clear choice. **Use provider** selects the connection. A new connection is saved locally.

**Fill missing** works across the entire project, including hidden rows. Check the destination before you confirm. The provider receives source lines, nearby text, speaker samples and glossary entries. A local proxy may forward them. Remote services may charge you. Use HTTPS for remote connections. **Stop after batch** lets current requests finish. Successful edits are saved as they arrive. Run **Fill missing** again to retry unresolved lines. Review translated text for meaning, tone and fit.

## Export

Check **Scan notes** for exclusions. **Review** flags provider failures or possible line overflow. Select **Export copy** and enter a new folder name outside the source. If lines are missing, the editor asks before retaining their original wording. Each export is a separate copy. File checks cover recognized data, while font selection, clipping and gameplay require manual testing. Only use projects you have permission to edit. An exported folder can still contain executable files from the input.

Drafts live under `drafts/` inside the local state directory. They include private text and are separate from completed command-line jobs and shared translation memory. Keep this directory private.

![Start screen with language controls and folder and archive buttons](start.png)

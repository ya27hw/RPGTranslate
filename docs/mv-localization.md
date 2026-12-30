# MV and MZ localization checks

Open the original game folder and choose the same languages to continue a desktop draft. The editor preserves the existing text, flags and corrections. A newly supported field appears as a missing row. The total can grow even when all earlier translations are present. Use **Fill missing** to request the new rows and retry rejected entries. The editor never starts a translation solely because a project was opened.

## Speaker boxes and plugin settings

With YEP_MessageCore enabled, literal names inside message name boxes are separate speaker rows. Edit the speaker label in its own row and keep the escape syntax in the message. One label can supply many locations. The exporter combines the two edits, preserves alignment and embedded actor references, then reopens the exported file to check both the speaker and the dialogue. Dynamic-only tags and punctuation stay in place.

The importer recognizes specific fields in active CustomizeConfigItem, Mano_InputConfig and TMGreedShop configurations. Known option names and their matching unlock commands share an edit. For commands that take a single argument, the writer uses a nonbreaking space inside multiword labels. Unknown references, expressions and unsupported commands stay untouched. Review import warnings when using modified plugins.

## Consistency and corrections

Exact matches across character, enemy and speaker labels can reuse a validated translation. Item and skill names form a separate group. Dialogue and place names keep their own contexts. Manual overrides remain independent. The editor flags disagreements for review and includes them in the review CSV. Explicit retranslation still requests a new result.

The editor checks English inventory labels against a conservative two-column estimate. It can flag a few unmistakable weapon-category conflicts in Japanese-to-English labels. These are review hints. A custom font, window size or unusual phrasing calls for a playtest.

Name conflicts are checked against event comparisons. Unrelated display aliases may share a translation. Percentage prose and actual formatting placeholders are checked separately, including at line breaks. Retrying a saved width or placeholder error supplies the relevant correction to the translator.

## Name entry and export

For English exports with translated name comparisons tied to name prompts, RPGTranslate checks a conservative set of characters available on the stock Latin input screen and the shortest prompt for that actor. If needed, the exported copy switches the Japanese or Russian system locale to English. This also affects other locale-aware behavior such as fonts. The original data and engine scripts stay untouched. A mix of incompatible translated and untranslated comparison names must be resolved before export.

Check the naming screen, conditional branches, option unlocks, long menu labels and save/load in the exported copy. File verification checks the saved data. Runtime plugins can override standard behavior. Other plugin schemas, scripted text and text baked into images may still need separate work.

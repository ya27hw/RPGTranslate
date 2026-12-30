# Dialogue and combat context

RPGTranslate supplies the following information to the selected provider for new MV and MZ translations. This works for batch jobs and selected rows, including a single line. Character analysis remains optional.

- **Changing names.** An event can put an address or a noun into an actor's name and insert it later in dialogue. RPGTranslate marks these insertions and can show up to two short examples from an event list with one source value for that slot. A reference inside a speaker box alone does not count.
- **Skills.** The name, description and battle messages for the same skill help identify what the move does. The model should keep the name short and preserve the difference between a precise target and an intentionally indirect remark.
- **Status effects.** Battle messages get the state name, the role of the message, and available stock stat and duration information. Custom mechanics may differ. No plugin code, formulas or database notes are evaluated.

## Japanese to English

When a model adds a gender annotation to an ordinary pronoun used as an insertion, the translator can remove the annotation. It leaves literal source labels and names used in branch comparisons alone. Common pronouns and ambiguous body terms are excluded from automatic glossary hints so a menu label does not dictate a character's tone.

When several requested skill names have the same source title and a matching explicit rank suffix, RPGTranslate can translate the title once and substitute each rank number. It checks the returned suffix, number, control codes and width. Unusable results fall back to translation. Bare numbers do not establish a rank. Descriptions and battle messages remain independent.

With retries enabled, a possible change of sense or register can trigger one focused retry on the affected row. A persistent wording warning is advisory. See the editor's quality warnings or the CLI job report under `fidelity_warnings`. The job summary includes `fidelity_warning_count`. A warning alone does not prove that a line is wrong.

## Reviewing an existing translation

Saved translations stay in place until you edit or explicitly retranslate them. Check the complete sentence after substituting the possible names, including the form used after a possessive. Read the tutorial, action menu and battle log together. Keep clinical, crude, playful and indirect language distinct wherever the source makes that distinction. Export to a separate copy and use **Verify copy**. Review the actual screen for custom layouts and runtime substitutions.

"""Context for fields that get assembled into sentences by the game engine."""

from collections import defaultdict
import re
import unicodedata

_ADDRESS = frozenset(
    (
        "あなた",
        "アナタ",
        "貴方",
        "貴女",
        "貴男",
        "お前",
        "君",
        "キミ",
        "アンタ",
        "あんた",
    )
)
_GENDER = re.compile(
    r"(you)\s*(?:\(\s*(?:male|female|m|f)\s*\)|\[\s*(?:male|female)\s*\])", re.I
)
_ACTOR = re.compile(r"\\N\[(\d{1,9})\]", re.I | re.ASCII)
_INDIRECT = re.compile(r"あの場所|大(?:事|切)な(?:ところ|所)")
_ANATOMY = re.compile(
    r"手首|足首|肩|肘"
)
_VAGUE = re.compile(r"\b(?:vague targets|down[\s‐‑–-]+there)\b", re.I)
_SKILL = re.compile(r"skills /(\d+)/(name|description|message[12])$")
_ADDRESS_NOTE = "Translate the pronoun without adding a gender annotation."
_STATUS_NOTE = "Check the stat effect. Express loss of strength without implying an unrelated condition."
_SKILL_NOTE = "Use a precise combat action or target supported by the skill fields. Replace vague location phrases with the actual move. Preserve ranks."
_BODY_NOTE = "Recheck the source register and anatomy. Use natural phrasing for this speaker and field without adding or hiding detail."


def _source(value):
    return unicodedata.normalize("NFKC", value).strip()


def warning(unit, value):
    """Conservative Japanese/English cues, also used for reviews of saved drafts."""
    if not value:
        return ""
    if unit.kind == "name" and unit.actor_id and not unit.compares_name:
        if _source(unit.text) in _ADDRESS and _GENDER.fullmatch(value.strip()):
            return _ADDRESS_NOTE
    if unit.kind == "message" and unit.state_context:
        if re.search(r"力が?抜け|脱力", unit.text) and re.search(
            r"\blimp\b", value, re.I
        ):
            return _STATUS_NOTE
    if unit.kind == "name" and unit.actor_id and not unit.compares_name:
        if _INDIRECT.fullmatch(_source(unit.text)) and value.strip().lower() == "thing":
            return "Check the insertion examples. Use a natural body noun that fits the action and tone. Avoid an ambiguous standalone noun."
    if not _VAGUE.search(value):
        return ""
    source = _source(unit.text)
    if (unit.kind == "skill" or unit.context.startswith("skills /")) and (
        _INDIRECT.search(source) or _ANATOMY.search(source)
    ):
        return _SKILL_NOTE
    if _ANATOMY.search(source) and not _INDIRECT.search(source):
        return _BODY_NOTE
    if unit.kind == "name" and unit.actor_id and _INDIRECT.fullmatch(source):
        return "Use a natural noun that fits after a possessive. Do not use a location phrase or the stock phrase vague targets."
    if _INDIRECT.search(source) and re.search(r"\bvague targets\b", value, re.I):
        return _BODY_NOTE
    return ""


def contextual_term(term):
    """Avoid imposing a standalone UI or pronoun gloss on running dialogue."""
    return term in _ADDRESS or bool(_INDIRECT.fullmatch(term))


# Only group explicit rank suffixes. Bare numbers can identify entirely different
# attacks. Never infer a progression from record order or a partial match.
_RANK = re.compile(r"(.+?)\s+((?:Lv\.?|Level|Rank)\s*)([0-9]{1,4})", re.I)


def rank(unit):
    if (
        unit.kind == "skill"
        and len(unit.text) <= 160
        and _SKILL.fullmatch(unit.context)
        and "\\" not in unit.text
    ):
        return _RANK.fullmatch(unit.text)
    return None


def rank_links(rows, pending, links):
    """Share a newly requested move name, never an old or manually saved value."""
    excluded = links.keys() | set(links.values())
    leaders = {}
    for k in pending:
        if k in excluded:
            continue
        item = rank(rows[k][0])
        if item:
            group = (item[1], item[2])
            main = leaders.setdefault(group, k)
            if main != k:
                links[k] = main


def adapt_rank(anchor, value, unit):
    """Substitute the rank only after verifying both source and response suffixes."""
    if anchor.text == unit.text:
        return value
    if len(value) > 200:
        return None
    old, new, answer = rank(anchor), rank(unit), _RANK.fullmatch(value)
    if (
        old
        and new
        and answer
        and old[1] == new[1]
        and old[2] == new[2]
        and old[3] == answer[3]
        and not warning(anchor, value)
    ):
        return value[: answer.start(3)] + new[3]
    return None


class Context:
    """Index local field relationships once. No scripts, notes or inferred cast."""

    def __init__(self, docs, engine):
        self.skills = defaultdict(dict)
        self.address_slots = set()
        self.inline_slots = set()
        self.renamed = set()
        self.examples = defaultdict(list)
        if engine not in ("mv", "mz"):
            return
        from .text import CONTROL

        for doc in docs.values():
            # Branches can set different values for one slot. Only use samples
            # from a command list with a single unambiguous source assignment.
            assignments = defaultdict(set)
            samples = defaultdict(list)
            for u in doc.units:
                if (
                    u.kind == "name"
                    and u.actor_id
                    and "/list/" in u.key
                    and not u.compares_name
                ):
                    self.renamed.add(u.actor_id)
                    assignments[u.key.partition("/list/")[0], u.actor_id].add(u.text)
                    if _source(u.text) in _ADDRESS:
                        self.address_slots.add(u.actor_id)
                elif u.kind == "dialogue" and "\\" in u.text:
                    # An actor inside a namebox is the speaker, not an inline noun.
                    for token in CONTROL.findall(u.text):
                        if match := _ACTOR.fullmatch(token):
                            actor = int(match[1])
                            self.inline_slots.add(actor)
                            slot = (u.key.partition("/list/")[0], actor)
                            if (
                                slot in assignments
                                and len(samples[slot]) < 2
                                and len(u.text) <= 160
                            ):
                                example = CONTROL.sub(
                                    lambda m: (
                                        "<slot>"
                                        if m[0].lower() == token.lower()
                                        else "…"
                                    ),
                                    u.text,
                                )
                                if example not in samples[slot]:
                                    samples[slot].append(example)
                elif match := _SKILL.fullmatch(u.context):
                    self.skills[match[1]][match[2]] = u.text[:160]
            for slot, lines in samples.items():
                if len(assignments[slot]) == 1:
                    source = next(iter(assignments[slot]))
                    examples = self.examples[slot[1], source]
                    examples.extend(lines[: 2 - len(examples)])
        self.inline_slots.intersection_update(self.renamed)

    def inline(self, u):
        return (
            u.kind == "name" and u.actor_id in self.inline_slots and not u.compares_name
        )

    def clean(self, u, answer):
        """Only remove a model-added label on an unambiguous inline pronoun."""
        if self.inline(u) and _source(u.text) in _ADDRESS:
            if match := _GENDER.fullmatch(answer.strip()):
                return match[1]
        return answer

    def describe(self, u, codes, depth):
        if u.state_context:
            return {"state_effect": u.state_context} if depth >= 0 else {}
        if match := _SKILL.fullmatch(u.context):
            siblings = {
                name: value
                for name, value in self.skills.get(match[1], {}).items()
                if name != match[2] and (depth > 0 or name == "name")
            }
            info = {"skill_fields": siblings} if siblings and depth >= 0 else {}
            if rank(u):
                info["rank_suffix"] = rank(u)[2] + rank(u)[3]
            return info
        if self.inline(u):
            info = {
                "usage": "inline address"
                if _source(u.text) in _ADDRESS
                else "inline substitution"
            }
            if _INDIRECT.fullmatch(_source(u.text)):
                info["usage"] = "possible inline body noun after a possessive"
            if depth > 0 and (examples := self.examples.get((u.actor_id, u.text))):
                info["usage_examples"] = examples
            return info
        if u.kind == "dialogue" and codes:
            hints = {}
            for i, code in enumerate(codes):
                if (token := _ACTOR.fullmatch(code)) and int(
                    token[1]
                ) in self.inline_slots:
                    hints[f"[[RT{i}]]"] = (
                        "may be a pronoun or title"
                        if int(token[1]) in self.address_slots
                        else "variable name or noun"
                    )
                    if len(hints) == 8:
                        break
            if hints and depth >= 0:
                return {"insertions": hints}
        return {}

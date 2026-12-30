"""Scope exact comparisons separately from reusable display terminology."""

from collections import defaultdict


def supplement(unit):
    return unit.kind == "speaker" or unit.context.startswith("plugin field ")


def comparison_domains(docs, mapped, engine):
    """Only names used by a tested actor can participate in its name condition.

    Guard tested literals against roster collisions. Temporary renames for
    unrelated actors, nicknames, map titles and speaker labels are display text.
    Older engines without actor metadata retain their conservative protection.
    """
    compared = {
        u.actor_id for doc in docs.values() for u in doc.units if u.compares_name
    }
    fallback = 0 in compared or (
        not compared
        and any(
            "Actor names are compared" in w
            for doc in docs.values()
            for w in doc.warnings
        )
    )
    result = {}
    for path, doc in docs.items():
        for u in doc.units:
            if u.kind == "config_option":
                result[mapped[path, u.key]] = "option"
            elif u.kind == "name":
                if fallback:
                    keep = engine in ("2000", "2003") or not u.context.endswith(
                        ("/displayName", "@display_name")
                    )
                else:
                    keep = u.actor_id in compared or (
                        compared
                        and u.actor_id
                        and u.context.startswith("actors ")
                        and u.key.endswith("/name")
                    )
                if keep:
                    k = mapped[path, u.key]
                    if fallback or u.compares_name:
                        result[k] = "actor"
                    else:
                        result.setdefault(k, "candidate")
    return result


def clash(a, b):
    """Options use their own namespace. Only a tested name changes a branch."""
    if "option" in (a, b):
        return a == b
    return "actor" in (a, b)


def collision(seen, role, source, value):
    other, original = seen.setdefault((role == "option", value), (role, source))
    return source != original and clash(role, other)


def input_checks(docs):
    limits = {}
    for doc in docs.values():
        for actor, limit in doc.name_inputs:
            limits[actor] = min(limits.get(actor, limit), limit)
    if limits:
        for rel, doc in docs.items():
            for u in doc.units:
                if u.compares_name and u.actor_id in limits:
                    yield rel, u, limits[u.actor_id]


def family(u):
    # Exact matches only. A place, sentence or ordinary menu word may depend on
    # its context even when its source is spelled like somebody's name.
    if u.kind in ("enemy", "speaker") or (
        u.kind == "name" and not u.context.endswith(("/displayName", "@display_name"))
    ):
        return ("character", u.text)
    if u.kind in ("item", "skill"):
        return ("equipment", u.text)


def reuse_plan(rows, group, pending, results, protected):
    """Choose a deterministic source row. Never replace a conflicting saved edit."""
    groups = defaultdict(list)
    for k in group:
        signature = family(rows[k][0])
        if signature:
            groups[signature].append(k)
    waiting = set(pending)
    links = {}
    for matches in groups.values():
        if len(matches) == 1:
            continue
        saved = {results[k]: k for k in matches if k in results}
        if len(saved) > 1:
            continue
        missing = [k for k in matches if k in waiting and k not in protected]
        if not missing:
            continue
        main = next(iter(saved.values())) if saved else missing[0]
        for k in missing:
            if k != main:
                links[k] = main
    return links

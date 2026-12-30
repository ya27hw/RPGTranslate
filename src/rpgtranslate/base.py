"""Shared contract. Locators must be stable across extraction after injection."""

from dataclasses import dataclass, field
from typing import Callable


# Shared RPG Maker command boundaries for choices, flow control, transfers and battles.
SCENE_BREAKS = frozenset(
    (
        0,
        102,
        103,
        104,
        111,
        112,
        113,
        115,
        117,
        118,
        119,
        201,
        301,
        351,
        352,
        353,
        354,
        402,
        403,
        404,
        411,
        412,
        413,
        601,
        602,
        603,
        604,
    )
)


@dataclass(frozen=True)
class Unit:
    key: str
    text: str
    kind: str
    context: str = ""
    speaker: str = ""
    encoding: str = "utf-8"
    limit: int = 0
    scene: str = ""
    actor_id: int = 0
    compares_name: bool = False
    name_limit: int = 0
    # Untrusted reference data only. It is not part of a draft's identity.
    state_context: str = field(default="", compare=False, repr=False)


@dataclass
class Document:
    units: list[Unit]
    render: Callable[[dict[str, str]], bytes]
    warnings: list[str] = field(default_factory=list)
    name_inputs: tuple[tuple[int, int], ...] = ()
    name_prefixed_messages: tuple[Unit, ...] = ()

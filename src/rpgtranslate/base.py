"""Shared contract. Locators must be stable across extraction after injection."""

from dataclasses import dataclass, field
from typing import Callable


@dataclass(frozen=True)
class Unit:
    key: str
    text: str
    kind: str
    context: str = ""
    speaker: str = ""
    encoding: str = "utf-8"
    limit: int = 0


@dataclass
class Document:
    units: list[Unit]
    render: Callable[[dict[str, str]], bytes]
    warnings: list[str] = field(default_factory=list)

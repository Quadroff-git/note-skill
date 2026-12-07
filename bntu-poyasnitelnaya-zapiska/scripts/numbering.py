"""Assign section, figure, listing, table, and cross-reference numbers."""
from __future__ import annotations

import re
from collections import defaultdict

from model import (
    BibliographyList, BuildError, BulletList, Chapter, Code, Figure, Heading,
    OrderedList, Para, Table,
)

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def slugify(text: str) -> str:
    out = []
    for ch in text.lower():
        if ch in TRANSLIT:
            out.append(TRANSLIT[ch])
        elif ch.isalnum() and ch.isascii():
            out.append(ch)
        elif ch in "-_":
            out.append(ch)
        else:
            out.append("-")
    slug = re.sub(r"-+", "-", "".join(out)).strip("-")
    return (slug or "item")[:48]


class Resolver:
    def __init__(self, chapters: list[Chapter]):
        self.chapters = chapters
        self.labels: dict[str, str] = {}
        self.warnings: list[str] = []
        self._counters: dict[str, dict[str, int]] = defaultdict(lambda: {"fig": 0, "tbl": 0})
        self._global = {"fig": 0, "tbl": 0}
        self._keys: set[str] = set()
        self._h1_seq = 0
        self._h2_seq = 0
        self._h3_seq = 0
        self._current_key = ""
        self._current_h1_number = ""

    def _register(self, kind: str, label: str, value: str) -> None:
        key = f"{kind}:{label}"
        base = key
        n = 2
        while key in self.labels and self.labels[key] != value:
            key = f"{base}-{n}"
            n += 1
        self.labels[key] = value

    def _next(self, kind: str) -> str:
        # Listings share the figure counter, but keep their own reference prefix.
        counter_kind = "fig" if kind == "lst" else kind
        if self._current_key:
            self._counters[self._current_key][counter_kind] += 1
            return f"{self._current_key}.{self._counters[self._current_key][counter_kind]}"
        self._global[counter_kind] += 1
        return str(self._global[counter_kind])

    def _heading(self, h: Heading) -> None:
        if h.level == 1:
            self._current_key = h.number if h.kind in ("numbered", "appendix") else ""
            self._current_h1_number = h.number
            self._h2_seq = 0
            self._h3_seq = 0
            if h.kind == "numbered":
                self._h1_seq += 1
                if h.number != str(self._h1_seq):
                    raise BuildError(
                        f"{h.text!r}: H1 number {h.number!r} is out of sequence; "
                        f"expected {self._h1_seq}."
                    )
            if h.number and h.kind != "appendix":
                if h.number in self._keys:
                    raise BuildError(f"duplicate H1 number {h.number!r} ({h.text!r})")
                self._keys.add(h.number)
        elif h.level == 2:
            self._h2_seq += 1
            self._h3_seq = 0
            if self._current_key and h.kind == "numbered":
                expected = f"{self._current_key}.{self._h2_seq}"
                if h.number != expected:
                    self.warnings.append(
                        f"{h.text!r}: H2 number {h.number!r} is out of sequence; expected {expected!r}."
                    )
        elif h.level == 3:
            self._h3_seq += 1
            if self._current_key and h.number and not h.number.startswith(self._current_key + "."):
                self.warnings.append(
                    f"{h.text!r}: H3 number {h.number!r} does not start with the section number "
                    f"{self._current_key!r}."
                )
        label = h.label or slugify(h.text)
        self._register("sec", label, h.number or h.text)

    def _ensure_number(self, kind: str, explicit: str, caption: str, line: int) -> tuple[str, str]:
        number = self._next(kind)
        label = explicit.split(":", 1)[1] if explicit and ":" in explicit else (explicit or slugify(caption))
        self._register(kind, label, number)
        return number, label

    def run(self) -> "Resolver":
        for chapter in self.chapters:
            for block in chapter.blocks:
                if isinstance(block, Heading):
                    self._heading(block)
                elif isinstance(block, Figure):
                    block.number, label = self._ensure_number("fig", block.label, block.caption, block.line)
                    self.labels.setdefault(f"fig:{label}", block.number)
                elif isinstance(block, Code):
                    if block.file_label:
                        continue
                    if block.caption:
                        block.number, label = self._ensure_number("lst", block.label, block.caption, block.line)
                        # shared figure numbering: make the number reachable as a figure too
                        self.labels.setdefault(f"fig:{label}", block.number)
                    else:
                        self.warnings.append(
                            f"code block at line {block.line} has no caption and no file label; "
                            "it will be emitted without a number."
                        )
                elif isinstance(block, Table):
                    block.number, label = self._ensure_number("tbl", block.label, block.caption, block.line)
                    self.labels.setdefault(f"tbl:{label}", block.number)
        return self

    def resolve_text(self, text: str, allow_unresolved: bool = False) -> str:
        def repl(m):
            token = m.group(1)
            if token in self.labels:
                return self.labels[token]
            if allow_unresolved:
                return f"[?{token}]"
            raise BuildError(f"unresolved reference {{{{{token}}}}}")
        return re.sub(r"\{\{((?:fig|tbl|lst|sec):[^}]+)\}\}", repl, text)


def resolve(chapters: list[Chapter]) -> Resolver:
    return Resolver(chapters).run()

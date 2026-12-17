"""Document model shared by the parser, numbering pass, and writer."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


class BuildError(Exception):
    """A user-fixable build error (missing image, bad heading, unresolved ref)."""


@dataclass
class Heading:
    level: int
    text: str
    number: str = ""
    kind: str = "numbered"          # numbered | structural | appendix
    label: str = ""
    style: str = ""

    @property
    def toc_text(self) -> str:
        return self.text


# Structural H1 sections that get one free line after the heading.
BLANK_AFTER_HEADINGS = {
    "ВВЕДЕНИЕ",
    "ЗАКЛЮЧЕНИЕ",
    "СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ",
    "СПИСОК ЛИТЕРАТУРЫ",
    "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ",
}


def heading_needs_blank_after(h: Heading) -> bool:
    return (h.level == 1 and h.kind == "structural"
            and h.text.strip().upper() in BLANK_AFTER_HEADINGS)


@dataclass
class Para:
    text: str


@dataclass
class BulletList:
    items: list[str]


@dataclass
class OrderedList:
    items: list[str]


@dataclass
class BibliographyList:
    items: list[str]


@dataclass
class Figure:
    path: str
    caption: str
    label: str = ""
    width: str = ""
    number: str = ""
    line: int = 0


@dataclass
class Code:
    text: str
    caption: str = ""
    label: str = ""
    lang: str = ""
    file_label: str = ""
    number: str = ""
    line: int = 0


@dataclass
class Table:
    caption: str
    rows: list[list[str]]
    label: str = ""
    number: str = ""
    line: int = 0


Block = Heading | Para | BulletList | OrderedList | BibliographyList | Figure | Code | Table


@dataclass
class Chapter:
    path: Path
    slug: str
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Meta:
    raw: dict

    def get(self, key: str, default=""):
        value = self.raw.get(key, default)
        return default if value is None else value

    @property
    def document_type(self) -> str:
        return str(self.get("document_type", "КУРСОВОЙ ПРОЕКТ")).strip()

    @property
    def is_coursework(self) -> bool:
        return "работ" in self.document_type.lower()

    @property
    def project_word(self) -> str:
        return "курсовой работе" if self.is_coursework else "курсовому проекту"

    @property
    def header_name(self) -> str:
        explicit = str(self.get("header_name", "")).strip()
        if explicit:
            return explicit
        full = str(self.get("student_full", "")).strip()
        short = str(self.get("student", "")).strip()
        name = full or short
        group = str(self.get("group", "")).strip()
        if name and group:
            return f"{name}, гр. {group}"
        return name

    @property
    def title_style(self) -> str:
        return str(self.get("title_style", "guideline")).strip().lower()

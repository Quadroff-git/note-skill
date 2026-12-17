"""Small Markdown parser for the subset used by the note skill.

Supported: headings, paragraphs, bullet/ordered lists, figures, fenced code,
pipe tables, ``::: table`` and ``::: file`` directives, and inline emphasis,
inline code, draft markers, and ``{{ref}}`` tokens.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from model import (
    BibliographyList, BuildError, BulletList, Chapter, Code, Figure, Heading,
    Meta, OrderedList, Para, Table,
)

HEADING_RE = re.compile(r"^(#{1,3})\s+(.*?)\s*$")
NUMBER_RE = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(.+)$")
NUMBER_DOT_RE = re.compile(r"^(\d+(?:\.\d+)*)\.\s*(.+)$")
APPENDIX_NUMBER_RE = re.compile(r"^([А-ЯA-Z]\.\d+(?:\.\d+)*)\.?\s+(.+)$")
APPENDIX_RE = re.compile(r"^ПРИЛОЖЕНИЕ\s+([А-ЯA-Z])\b(.*)$", re.IGNORECASE)
IMAGE_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)(?:\{([^}]*)\})?\s*$")
FENCE_RE = re.compile(r"^```(.*)$")
CAPTION_RE = re.compile(r'caption="([^"]*)"')
LABEL_RE = re.compile(r"#((?:fig|tbl|lst):[A-Za-z0-9_-]+)")
WIDTH_RE = re.compile(r"width=([0-9]+%?)")
TABLE_START_RE = re.compile(r"^:::\s*table\s+\"(.*?)\"(?:\s*\{([^}]*)\})?\s*$")
FILE_START_RE = re.compile(r"^:::\s*file\s+\"(.*?)\"\s*$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")

STRUCTURAL = {
    "ВВЕДЕНИЕ", "ЗАКЛЮЧЕНИЕ", "СОДЕРЖАНИЕ", "ОГЛАВЛЕНИЕ",
    "СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ", "СПИСОК ЛИТЕРАТУРЫ",
    "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ",
    "АННОТАЦИЯ", "РЕФЕРАТ", "ПРИЛОЖЕНИЕ",
}


def _strip_label(text: str) -> tuple[str, str]:
    m = LABEL_RE.search(text)
    if not m:
        return text.strip(), ""
    return (text[:m.start()] + text[m.end():]).strip(), m.group(1)


def classify_heading(level: int, raw: str, line: int) -> Heading:
    text, label = _strip_label(raw)
    m = APPENDIX_RE.match(text)
    if m:
        letter = m.group(1).upper()
        rest = ("ПРИЛОЖЕНИЕ " + letter + m.group(2)).strip()
        return Heading(level, rest, letter, "appendix", label or f"appendix-{letter}")
    if level == 1:
        # A numbered H1 is a numbered section even when the author typed it in
        # capitals; the builder renders numbered H1s in capitals anyway.
        m = NUMBER_RE.match(text) or NUMBER_DOT_RE.match(text) or APPENDIX_NUMBER_RE.match(text)
        if m:
            return Heading(level, text.upper(), m.group(1), "numbered", label)
    upper = text.upper().replace("Ё", "Е")
    if upper in STRUCTURAL or text.isupper():
        if level == 1 and upper in STRUCTURAL:
            # Structural H1 titles are capitals too, even if typed in title case.
            text = text.upper()
        return Heading(level, text, "", "structural", label)
    m = NUMBER_RE.match(text) or NUMBER_DOT_RE.match(text) or APPENDIX_NUMBER_RE.match(text)
    if m:
        return Heading(level, text, m.group(1), "numbered", label)
    if level == 1:
        raise BuildError(
            f"line {line}: H1 {text!r} is neither numbered nor a known structural "
            f"heading. Add a number (e.g. '1 Обзор') or use a title from {sorted(STRUCTURAL)}."
        )
    return Heading(level, text, "", "numbered", label)


def parse_info(info: str) -> tuple[str, str, str]:
    info = info.strip()
    lang = info.split()[0] if info and not info.startswith(("caption=", "#" )) else ""
    cap = CAPTION_RE.search(info)
    label = LABEL_RE.search(info)
    return (cap.group(1).strip() if cap else "", label.group(1) if label else "", lang)


def parse_table_rows(lines: list[str], start_line: int) -> list[list[str]]:
    rows: list[list[str]] = []
    for offset, raw in enumerate(lines):
        if not raw.strip():
            continue
        if TABLE_SEP_RE.match(raw):
            continue
        cells = [c.strip() for c in raw.strip().strip("|").split("|")]
        if cells and all(not c for c in cells):
            continue
        rows.append(cells)
    if not rows:
        raise BuildError(f"line {start_line}: table has no rows")
    width = max(len(r) for r in rows)
    return [r + [""] * (width - len(r)) for r in rows]


def parse_chapter(path: Path) -> Chapter:
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks: list = []
    i = 0
    in_bibliography = False
    pending_file = ""
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("<!--"):
            while i < len(lines) and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        m = HEADING_RE.match(stripped)
        if m:
            level = len(m.group(1))
            heading = classify_heading(level, m.group(2), i + 1)
            blocks.append(heading)
            if level == 1:
                in_bibliography = heading.text.upper().startswith("СПИСОК ИСПОЛЬЗОВАННОЙ")
            i += 1
            continue
        if stripped.startswith("```"):
            _, label, lang = parse_info(stripped[3:])
            cap = CAPTION_RE.search(stripped[3:])
            caption = cap.group(1).strip() if cap else ""
            code_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i].rstrip("\n"))
                i += 1
            if i >= len(lines):
                raise BuildError(f"line {i + 1}: unclosed code fence")
            i += 1
            text = "\n".join(code_lines)
            if pending_file:
                blocks.append(Code(text=text, file_label=pending_file, line=i))
                pending_file = ""
            else:
                blocks.append(Code(text=text, caption=caption, label=label, lang=lang, line=i))
            continue
        tf = TABLE_START_RE.match(stripped)
        if tf:
            caption = tf.group(1)
            attrs = tf.group(2) or ""
            label = LABEL_RE.search(attrs)
            table_lines: list[str] = []
            start = i
            i += 1
            while i < len(lines) and lines[i].strip() != ":::":
                table_lines.append(lines[i])
                i += 1
            if i >= len(lines):
                raise BuildError(f"line {start + 1}: unclosed ::: table block")
            i += 1
            blocks.append(Table(caption, parse_table_rows(table_lines, start + 1),
                                label.group(1) if label else "", line=start + 1))
            continue
        ff = FILE_START_RE.match(stripped)
        if ff:
            pending_file = ff.group(1)
            i += 1
            continue
        im = IMAGE_RE.match(stripped)
        if im:
            caption, target, attrs = im.group(1).strip(), im.group(2).strip(), im.group(3) or ""
            label = LABEL_RE.search(attrs)
            width = WIDTH_RE.search(attrs)
            blocks.append(Figure(target, caption, label.group(1) if label else "",
                                 width.group(1) if width else "", line=i + 1))
            i += 1
            continue
        if stripped.startswith(("- ", "* ")):
            items = []
            start = i
            while i < len(lines) and lines[i].strip().startswith(("- ", "* ")):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(BulletList(items))
            continue
        if re.match(r"^\d+[.)]\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+[.)]\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+[.)]\s+", "", lines[i].strip()))
                i += 1
            blocks.append(BibliographyList(items) if in_bibliography else OrderedList(items))
            continue
        if stripped.startswith("$$"):
            raise BuildError(f"line {i + 1}: formulas are not supported in v1; insert the equation manually")
        if stripped.startswith(":::"):
            raise BuildError(f"line {i + 1}: unknown directive {stripped!r}")
        # paragraph: join consecutive plain lines
        para_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("```", ":::", "#", "![", "- ", "* ")):
                break
            if re.match(r"^\d+[.)]\s+", nxt):
                break
            para_lines.append(nxt)
            i += 1
        blocks.append(Para(" ".join(para_lines)))
    return Chapter(path=path, slug=path.stem, blocks=blocks)


def load_project(project: Path) -> tuple[Meta, list[Chapter], list[Path]]:
    if project.is_file():
        meta_path = project.with_name("_meta.yaml")
        if meta_path.exists():
            raw = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
        else:
            raw = {}
        meta = Meta(raw)
        return meta, [parse_chapter(project)], [project]
    meta_path = project / "_meta.yaml"
    if not meta_path.exists():
        raise BuildError(f"{meta_path} not found. Run init_project.py or add _meta.yaml.")
    raw = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
    files = sorted(project.glob("[0-9][0-9]-*.md"))
    if not files:
        raise BuildError(f"no chapter files matching NN-*.md in {project}")
    return Meta(raw), [parse_chapter(p) for p in files], files

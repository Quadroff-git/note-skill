"""Minimal OOXML helpers for the BNTU note skill.

Only the parts this skill needs are implemented: WordprocessingML paragraphs,
runs, styles, numbering, fields, tables, images, sections, and package I/O.
"""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Iterable

from lxml import etree

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dc": "http://purl.org/dc/elements/1.1/",
    "dcterms": "http://purl.org/dc/terms/",
    "dcmitype": "http://purl.org/dc/dcmitype/",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
    "ep": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties",
    "vt": "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes",
    "xml": "http://www.w3.org/XML/1998/namespace",
}


def qn(tag: str) -> str:
    """Return a Clark-notation name for a ``prefix:local`` tag."""
    prefix, local = tag.split(":", 1)
    return "{%s}%s" % (NS[prefix], local)


def E(tag: str, *children, **attrs):
    """Create an element. Attribute names may use ``prefix:local``."""
    el = etree.Element(qn(tag if ":" in tag else "w:" + tag), nsmap=None)
    for key, value in attrs.items():
        if value is None:
            continue
        attr = qn(key) if ":" in key else key
        el.set(attr, str(value))
    for child in children:
        if child is None:
            continue
        if isinstance(child, str):
            el.text = child
        else:
            el.append(child)
    return el


def sub(parent, tag: str, *children, **attrs):
    el = E(tag, *children, **attrs)
    parent.append(el)
    return el


def W(tag: str, *children, **attrs):
    return E("w:" + tag, *children, **attrs)


def text_run(text: str, rstyle: str | None = None, preserve: bool = True):
    r = W("r")
    if rstyle:
        sub(r, "rPr", W("rStyle", **{"w:val": rstyle}))
    t = W("t", **({"xml:space": "preserve"} if preserve else {}))
    t.text = text
    r.append(t)
    return r


def field_run(instr: str, cached: str = ""):
    """Return a list of runs that form a simple field."""
    runs = []
    r1 = W("r"); sub(r1, "fldChar", **{"w:fldCharType": "begin"}); runs.append(r1)
    r2 = W("r")
    it = W("instrText", **{"xml:space": "preserve"}); it.text = " %s " % instr
    r2.append(it); runs.append(r2)
    r3 = W("r"); sub(r3, "fldChar", **{"w:fldCharType": "separate"}); runs.append(r3)
    if cached:
        runs.append(text_run(cached, preserve=True))
    r4 = W("r"); sub(r4, "fldChar", **{"w:fldCharType": "end"}); runs.append(r4)
    return runs


def paragraph(style: str | None = None, runs: Iterable | None = None,
              ppr_extra: Iterable | None = None):
    p = W("p")
    ppr = W("pPr")
    if style:
        sub(ppr, "pStyle", **{"w:val": style})
    for extra in ppr_extra or []:
        if extra is not None:
            ppr.append(extra)
    if len(ppr):
        p.append(ppr)
    for r in runs or []:
        p.append(r)
    return p


def page_break_run():
    r = W("r")
    sub(r, "br", **{"w:type": "page"})
    return r


def tab_run():
    r = W("r")
    r.append(W("tab"))
    return r


def text_of(p) -> str:
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


# ----------------------------- package I/O -----------------------------

def read_package(path: Path) -> tuple[dict[str, bytes], list[str]]:
    with zipfile.ZipFile(path) as zf:
        order = zf.namelist()
        parts = {name: zf.read(name) for name in order}
    return parts, order


def write_package(path: Path, parts: dict[str, bytes], order: list[str] | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    names = order or list(parts.keys())
    names = [n for n in names if n in parts]
    names += [n for n in parts if n not in names]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            zf.writestr(name, parts[name])

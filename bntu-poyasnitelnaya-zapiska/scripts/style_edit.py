#!/usr/bin/env python3
"""Edit one named style in a DOCX so all its paragraphs update at once."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from lxml import etree

from ooxml import NS, qn, read_package, write_package

W = NS["w"]


def cm_to_twips(value: float) -> str:
    return str(round(value / 2.54 * 1440))


def pt_to_twips(value: float) -> str:
    return str(round(value * 20))


RPR_ORDER = [
    "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike",
    "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid",
    "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz",
    "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign",
    "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath",
]
PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl",
    "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens",
    "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE",
    "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind",
    "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection",
    "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
    "sectPr", "pPrChange",
]


def _order_for(parent):
    if local_name(parent) == "rPr":
        return RPR_ORDER
    if local_name(parent) == "pPr":
        return PPR_ORDER
    return []


def local_name(el) -> str:
    return etree.QName(el).localname


def ensure_child(parent, tag: str, before: str | None = None):
    node = parent.find(qn(tag))
    if node is not None:
        return node
    node = etree.Element(qn(tag))
    if before:
        ref = parent.find(qn(before))
        if ref is not None:
            ref.addprevious(node)
            return node
    order = _order_for(parent)
    name = tag.split(":", 1)[-1]
    if name in order:
        rank = order.index(name)
        for child in parent:
            cname = local_name(child)
            if cname in order and order.index(cname) > rank:
                child.addprevious(node)
                return node
    parent.append(node)
    return node


def get_or_create_rpr(style):
    rpr = style.find(qn("w:rPr"))
    if rpr is None:
        rpr = etree.Element(qn("w:rPr"))
        style.append(rpr)
    return rpr


def get_or_create_ppr(style):
    ppr = style.find(qn("w:pPr"))
    if ppr is None:
        ppr = etree.Element(qn("w:pPr"))
        rpr = style.find(qn("w:rPr"))
        if rpr is not None:
            rpr.addprevious(ppr)
        else:
            style.append(ppr)
    return ppr


def set_on_off(parent, tag: str, enabled: bool):
    for child in list(parent.findall(qn(tag))):
        parent.remove(child)
    node = ensure_child(parent, tag)
    node.set(qn("w:val"), "1" if enabled else "0")


def main() -> int:
    parser = argparse.ArgumentParser(description="Edit a named style in a DOCX.")
    parser.add_argument("docx", type=Path)
    parser.add_argument("style_id")
    parser.add_argument("--font")
    parser.add_argument("--size", type=float, help="points")
    parser.add_argument("--bold", action="store_true")
    parser.add_argument("--no-bold", action="store_true")
    parser.add_argument("--italic", action="store_true")
    parser.add_argument("--no-italic", action="store_true")
    parser.add_argument("--align", choices=["left", "center", "right", "both"])
    parser.add_argument("--first-line", type=float, help="cm")
    parser.add_argument("--left-indent", type=float, help="cm")
    parser.add_argument("--line", type=float, help="multiplier, e.g. 1.15")
    parser.add_argument("--space-before", type=float, help="points")
    parser.add_argument("--space-after", type=float, help="points")
    parser.add_argument("--color", help="RRGGBB")
    args = parser.parse_args()

    if not args.docx.exists():
        print(f"error: {args.docx} not found", file=sys.stderr)
        return 2
    parts, order = read_package(args.docx)
    root = etree.fromstring(parts["word/styles.xml"])
    style = None
    for st in root.findall(qn("w:style")):
        if st.get(qn("w:styleId")) == args.style_id:
            style = st
            break
    if style is None:
        print(f"error: style {args.style_id!r} not found", file=sys.stderr)
        return 2
    stype = style.get(qn("w:type"))
    if stype == "table":
        print("error: table styles are edited directly in word/styles.xml or in Word/LibreOffice; "
              "see references/styles.md. style_edit supports paragraph/character styles.",
              file=sys.stderr)
        return 2

    changed = []
    if args.font:
        rpr = get_or_create_rpr(style)
        fonts = ensure_child(rpr, "w:rFonts")
        for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
            fonts.set(qn("w:" + attr), args.font)
        changed.append(f"font={args.font}")
    if args.size is not None:
        rpr = get_or_create_rpr(style)
        for tag in ("w:sz", "w:szCs"):
            ensure_child(rpr, tag).set(qn("w:val"), str(round(args.size * 2)))
        changed.append(f"size={args.size}pt")
    if args.bold or args.no_bold:
        rpr = get_or_create_rpr(style)
        set_on_off(rpr, "w:b", bool(args.bold))
        set_on_off(rpr, "w:bCs", bool(args.bold))
        changed.append(f"bold={bool(args.bold)}")
    if args.italic or args.no_italic:
        rpr = get_or_create_rpr(style)
        set_on_off(rpr, "w:i", bool(args.italic))
        set_on_off(rpr, "w:iCs", bool(args.italic))
        changed.append(f"italic={bool(args.italic)}")
    if args.color:
        rpr = get_or_create_rpr(style)
        ensure_child(rpr, "w:color").set(qn("w:val"), args.color)
        changed.append(f"color={args.color}")
    if args.align:
        ppr = get_or_create_ppr(style)
        ensure_child(ppr, "w:jc").set(qn("w:val"), args.align)
        changed.append(f"align={args.align}")
    if args.first_line is not None or args.left_indent is not None:
        ppr = get_or_create_ppr(style)
        ind = ensure_child(ppr, "w:ind")
        if args.first_line is not None:
            ind.attrib.pop(qn("w:hanging"), None)
            ind.set(qn("w:firstLine"), cm_to_twips(args.first_line))
            changed.append(f"first_line={args.first_line}cm")
        if args.left_indent is not None:
            ind.set(qn("w:left"), cm_to_twips(args.left_indent))
            changed.append(f"left_indent={args.left_indent}cm")
    if args.line is not None:
        ppr = get_or_create_ppr(style)
        sp = ensure_child(ppr, "w:spacing")
        sp.set(qn("w:line"), str(round(args.line * 240)))
        sp.set(qn("w:lineRule"), "auto")
        changed.append(f"line={args.line}")
    if args.space_before is not None or args.space_after is not None:
        ppr = get_or_create_ppr(style)
        sp = ensure_child(ppr, "w:spacing")
        if args.space_before is not None:
            sp.set(qn("w:before"), pt_to_twips(args.space_before))
            changed.append(f"space_before={args.space_before}pt")
        if args.space_after is not None:
            sp.set(qn("w:after"), pt_to_twips(args.space_after))
            changed.append(f"space_after={args.space_after}pt")

    if not changed:
        print("error: no change requested", file=sys.stderr)
        return 2
    parts["word/styles.xml"] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    write_package(args.docx, parts, order)
    print(f"updated {args.style_id}: " + ", ".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

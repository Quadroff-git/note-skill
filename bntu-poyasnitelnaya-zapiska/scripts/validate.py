#!/usr/bin/env python3
"""Validate a generated note: styles, direct formatting, content, TOC."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from lxml import etree

from ooxml import NS, qn, read_package
from render import RenderError, pdf_page_count

W = NS["w"]
REL = "http://schemas.openxmlformats.org/package/2006/relationships"

ALLOWED_PPR = {"pStyle", "numPr", "sectPr"}
ALLOWED_RPR = {"rStyle"}
ALLOWED_TBLPR = {"tblStyle", "tblW", "tblLook"}
ALLOWED_TCPR = {"tcW", "gridSpan", "vMerge"}
ALLOWED_TRPR = {"tblHeader", "trHeight", "cantSplit"}


def local(el) -> str:
    return etree.QName(el).localname


def style_map(styles_root):
    out = {}
    for st in styles_root.findall(qn("w:style")):
        sid = st.get(qn("w:styleId"))
        if sid:
            out[sid] = st
    return out


def _child_val(el, path: str, attr: str = "val"):
    node = el
    for part in path.split("/"):
        if node is None:
            return None
        node = node.find(qn("w:" + part))
    if node is None:
        return None
    return node.get(qn("w:" + attr))


def effective(style_id: str, styles: dict, kind: str = "rPr"):
    """Merge rPr or pPr along the basedOn chain (child wins)."""
    chain = []
    seen = set()
    sid = style_id
    while sid and sid in styles and sid not in seen:
        seen.add(sid)
        chain.append(styles[sid])
        sid = _child_val(styles[sid], "basedOn")
    merged = {}
    for st in reversed(chain):
        node = st.find(qn("w:" + kind))
        if node is None:
            continue
        for child in node:
            merged[local(child)] = child
    return merged


def check_direct_formatting(doc, errors):
    for p in doc.iter(qn("w:p")):
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            for child in ppr:
                name = local(child)
                if name == "rPr":
                    errors.append("paragraph-mark rPr is direct formatting")
                elif name not in ALLOWED_PPR:
                    errors.append(f"direct paragraph property w:{name}")
        for r in p.findall(qn("w:r")):
            rpr = r.find(qn("w:rPr"))
            if rpr is None:
                continue
            for child in rpr:
                if local(child) not in ALLOWED_RPR:
                    errors.append(f"direct run property w:{local(child)}")
    for tbl in doc.iter(qn("w:tbl")):
        tblpr = tbl.find(qn("w:tblPr"))
        if tblpr is not None:
            for child in tblpr:
                if local(child) not in ALLOWED_TBLPR:
                    errors.append(f"direct table property w:{local(child)}")
        for tr in tbl.findall(qn("w:tr")):
            trpr = tr.find(qn("w:trPr"))
            if trpr is not None:
                for child in trpr:
                    if local(child) not in ALLOWED_TRPR:
                        errors.append(f"direct row property w:{local(child)}")
        for tc in tbl.iter(qn("w:tc")):
            tcpr = tc.find(qn("w:tcPr"))
            if tcpr is not None:
                for child in tcpr:
                    if local(child) not in ALLOWED_TCPR:
                        errors.append(f"direct cell property w:{local(child)}")


def check_styles(styles_root, errors, warnings):
    styles = style_map(styles_root)

    def req(sid, kind, name, attr, value):
        if sid not in styles:
            errors.append(f"missing style {sid}")
            return
        eff = effective(sid, styles, kind)
        node = eff.get(name)
        if node is None:
            if value is not None:
                warnings.append(f"style {sid}: missing {kind}/{name}")
            return
        actual = node.get(qn("w:" + attr)) if attr else None
        if value is not None and actual != value:
            warnings.append(f"style {sid}: {kind}/{name}/{attr}={actual!r}, expected {value!r}")

    for sid in ("Normal", "BodyText", "Heading1", "Heading1Structural", "Heading2",
                "Heading3", "Caption", "TableCaption", "CodeBlock", "CodeLabel",
                "ListParagraph", "Bibliography", "TOC1", "TOC2", "TOC3",
                "Header", "BNTUTable"):
        if sid not in styles:
            errors.append(f"missing style {sid}")

    req("Normal", "rPr", "rFonts", "ascii", "Times New Roman")
    req("Normal", "rPr", "sz", "val", "28")
    req("BodyText", "rPr", "rFonts", "ascii", "Times New Roman")
    req("BodyText", "rPr", "sz", "val", "28")
    req("Normal", "pPr", "jc", "val", "both")
    req("Normal", "pPr", "ind", "firstLine", "680")
    req("Heading1", "rPr", "sz", "val", "28")
    req("Heading1", "rPr", "b", "val", None)
    req("Heading2", "rPr", "sz", "val", "28")
    req("Heading2", "rPr", "b", "val", None)
    req("Heading3", "rPr", "sz", "val", "28")
    req("Heading3", "rPr", "b", "val", None)
    req("Caption", "pPr", "jc", "val", "center")
    req("Caption", "pPr", "ind", "firstLine", "0")
    req("CodeBlock", "rPr", "rFonts", "ascii", "Courier New")
    req("CodeBlock", "rPr", "sz", "val", "20")
    req("Header", "rPr", "sz", "val", "24")


def check_document(doc, errors, warnings):
    styles = [el.get(qn("w:val")) for el in doc.iter(qn("w:pStyle"))]
    counts = {s: styles.count(s) for s in set(styles)}
    if counts.get("Heading1", 0) == 0 and counts.get("Heading1Structural", 0) == 0:
        errors.append("document has no H1 headings")
    if counts.get("BodyText", 0) == 0:
        warnings.append("document has no BodyText paragraphs")
    texts = ["".join(t.text or "" for t in p.iter(qn("w:t"))) for p in doc.iter(qn("w:p"))]
    joined = "\n".join(texts)
    for marker in ("[ФИО]", "[Тема]", "[Дисциплина]", "TODO", "[?"):
        if marker in joined:
            errors.append(f"unresolved placeholder/marker: {marker}")
    captions = 0
    table_caps = 0
    for p in doc.iter(qn("w:p")):
        st = p.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        sid = st.get(qn("w:val")) if st is not None else ""
        text = "".join(t.text or "" for t in p.iter(qn("w:t")))
        if sid == "Caption":
            captions += 1
            if not re.match(r"^Рисунок (?:\d+(?:\.\d+)?|[А-ЯA-Z]\.\d+) — .+", text):
                errors.append(f"bad figure/listing caption: {text!r}")
        elif sid == "TableCaption":
            table_caps += 1
            if not re.match(r"^Таблица (?:\d+(?:\.\d+)?|[А-ЯA-Z]\.\d+) — .+", text):
                errors.append(f"bad table caption: {text!r}")
    if 'instrText' in joined or any("TOC" in (t.text or "") for t in doc.iter(qn("w:instrText"))):
        pass
    else:
        if counts.get("Heading1", 0) or counts.get("Heading1Structural", 0):
            warnings.append("no TOC field found")
    return counts


def check_headers(parts, errors):
    for name in ("word/header2.xml",):
        data = parts.get(name)
        if not data:
            continue
        root = etree.fromstring(data)
        if not any("PAGE" in (t.text or "") for t in root.iter(qn("w:instrText"))):
            errors.append(f"{name}: missing PAGE field")
        check_direct_formatting(root, errors)


def check_sections(doc, errors, warnings):
    sects = list(doc.iter(qn("w:sectPr")))
    if not sects:
        errors.append("no sectPr")
        return
    for s in sects:
        mar = s.find(qn("w:pgMar"))
        if mar is None:
            errors.append("sectPr without pgMar")
            continue
        if mar.get(qn("w:left")) != "1985" or mar.get(qn("w:right")) != "851":
            warnings.append("unexpected horizontal margins (expected 35/15 mm)")
        top = mar.get(qn("w:top"))
        if top not in ("1418", "2022"):
            warnings.append(f"unexpected top margin {top}")


def check_toc(doc, pdf: Path, errors, warnings):
    entries = {}
    for p in doc.iter(qn("w:p")):
        st = p.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        sid = st.get(qn("w:val")) if st is not None else ""
        if sid not in ("TOC1", "TOC2", "TOC3"):
            continue
        text = "".join(t.text or "" for t in p.iter(qn("w:t")))
        m = re.match(r"^(.*?)(\d+)$", text)
        if m:
            entries[m.group(1).strip()] = int(m.group(2))
    if not entries:
        warnings.append("no TOC entries")
        return
    try:
        pages = pdf_page_count(pdf)
    except RenderError as exc:
        warnings.append(str(exc))
        return
    if pages < 17 or pages > 40:
        warnings.append(f"page count {pages} is outside the recommended 17–40 range")
    # Import lazily so validate.py can run without Poppler for style-only checks.
    from toc import heading_pages
    mapped = heading_pages(pdf, list(entries.keys()))
    for title, cached in entries.items():
        actual = mapped.get(title)
        if actual is None:
            warnings.append(f"TOC entry not found in PDF: {title!r}")
        elif actual != cached:
            errors.append(f"TOC page for {title!r} is {cached}, PDF says {actual}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a BNTU note DOCX.")
    parser.add_argument("docx", type=Path)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--styles-only", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    parts, _ = read_package(args.docx)
    errors: list[str] = []
    warnings: list[str] = []

    styles_root = etree.fromstring(parts["word/styles.xml"])
    check_styles(styles_root, errors, warnings)

    doc = etree.fromstring(parts["word/document.xml"])
    check_direct_formatting(doc, errors)
    check_headers(parts, errors)
    check_sections(doc, errors, warnings)
    if not args.styles_only:
        check_document(doc, errors, warnings)
    if args.pdf and not args.styles_only:
        check_toc(doc, args.pdf, errors, warnings)

    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    if errors or (args.strict and warnings):
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

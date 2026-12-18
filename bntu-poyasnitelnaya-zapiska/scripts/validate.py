#!/usr/bin/env python3
"""Validate a generated note: styles, direct formatting, content, TOC."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from lxml import etree

from ooxml import NS, qn, read_package
from render import RenderError, pdf_page_count, pdf_text_pages

W = NS["w"]
REL = "http://schemas.openxmlformats.org/package/2006/relationships"

ALLOWED_PPR = {"pStyle", "numPr", "sectPr"}
ALLOWED_RPR = {"rStyle"}
ALLOWED_TBLPR = {"tblStyle", "tblW", "tblLook"}
ALLOWED_TCPR = {"tcW", "gridSpan", "vMerge"}
ALLOWED_TRPR = {"tblHeader", "trHeight", "cantSplit"}

HEADING_LEVELS = {"Heading1": 1, "Heading1Structural": 1, "Heading2": 2, "Heading3": 3}
BLANK_STYLES = {"BlankLine", "BlankLineKeep"}
FRONT_PREFIXES = ("Title", "Note", "TOC")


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
                "Heading3", "Figure", "Caption", "TableCaption", "BlankLine",
                "BlankLineKeep", "CodeBlock", "CodeBlockKeep", "CodeLabel",
                "ListParagraph", "Bibliography", "TOC1", "TOC2", "TOC3", "Header",
                "BNTUTable"):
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
    req("ListParagraph", "pPr", "ind", "firstLine", "680")
    req("ListParagraph", "pPr", "ind", "left", "0")

    # Free lines are empty paragraphs, not paragraph space before/after.
    for sid in ("Heading1", "Heading1Structural", "Heading2", "Heading3", "Figure",
                "Caption", "TableCaption", "CodeLabel", "BlankLine", "BlankLineKeep"):
        req(sid, "pPr", "spacing", "before", "0")
        req(sid, "pPr", "spacing", "after", "0")
    req("BlankLine", "pPr", "ind", "firstLine", "0")
    # Keep rules: figures/listings stay with their captions and are not split
    # when they fit on one page.
    for sid, kind, name in (
        ("Figure", "pPr", "keepNext"), ("Figure", "pPr", "keepLines"),
        ("Caption", "pPr", "keepLines"), ("TableCaption", "pPr", "keepNext"),
        ("BlankLineKeep", "pPr", "keepNext"),
        ("CodeBlock", "pPr", "keepLines"), ("CodeBlockKeep", "pPr", "keepNext"),
    ):
        if sid in styles and name not in effective(sid, styles, kind):
            warnings.append(f"style {sid}: missing {kind}/{name}")


def check_numbering(parts, errors, warnings):
    """List definitions 1/2 put the marker on the paragraph indent, wrap at 0."""
    data = parts.get("word/numbering.xml")
    if not data:
        errors.append("missing word/numbering.xml")
        return
    root = etree.fromstring(data)
    abstracts = {a.get(qn("w:abstractNumId")): a
                 for a in root.findall(qn("w:abstractNum"))}
    nums = {}
    for n in root.findall(qn("w:num")):
        aid = n.find(qn("w:abstractNumId"))
        if aid is not None:
            nums[n.get(qn("w:numId"))] = aid.get(qn("w:val"))
    for num_id in ("1", "2"):
        abstract = abstracts.get(nums.get(num_id, ""))
        lvl = abstract.find(qn("w:lvl")) if abstract is not None else None
        if lvl is None:
            warnings.append(f"numbering numId {num_id}: level 0 not found")
            continue
        ind = lvl.find(qn("w:pPr") + "/" + qn("w:ind"))
        suff = lvl.find(qn("w:suff"))
        if (ind is None or ind.get(qn("w:left")) != "0"
                or ind.get(qn("w:firstLine")) != "680"):
            warnings.append(f"numbering numId {num_id}: level 0 ind is not left=0/firstLine=680")
        if suff is None or suff.get(qn("w:val")) != "space":
            warnings.append(f"numbering numId {num_id}: level 0 suffix is not space")
        if num_id == "1":
            marker = lvl.find(qn("w:lvlText"))
            if marker is None or marker.get(qn("w:val")) != "–":
                warnings.append("numbering numId 1: bullet marker is not the en dash –")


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
        elif sid == "Heading1" and text != text.upper():
            errors.append(f"numbered H1 is not uppercase: {text!r}")
    if 'instrText' in joined or any("TOC" in (t.text or "") for t in doc.iter(qn("w:instrText"))):
        pass
    else:
        if counts.get("Heading1", 0) or counts.get("Heading1Structural", 0):
            warnings.append("no TOC field found")
    return counts


def classify_body_item(el):
    local = etree.QName(el).localname
    if local == "tbl":
        return "table", "", ""
    st = el.find(qn("w:pPr") + "/" + qn("w:pStyle"))
    sid = st.get(qn("w:val")) if st is not None else ""
    text = "".join(t.text or "" for t in el.iter(qn("w:t")))
    if sid in BLANK_STYLES:
        kind = "blank"
    elif sid in HEADING_LEVELS:
        kind = "heading"
    elif sid == "Figure":
        kind = "figure"
    elif sid == "Caption":
        kind = "caption"
    elif sid == "TableCaption":
        kind = "table_caption"
    elif sid in ("CodeBlock", "CodeLabel"):
        kind = "code"
    elif sid.startswith(FRONT_PREFIXES):
        kind = "front"
    else:
        kind = "text"
    return kind, sid, text


def check_free_lines(doc, errors):
    """Check the методичка's one-free-line contract in the body section."""
    body = doc.find(qn("w:body"))
    if body is None:
        return
    items = [classify_body_item(el) for el in body
             if etree.QName(el).localname in ("p", "tbl")]
    start = 0
    while start < len(items) and items[start][0] == "front":
        start += 1
    items = items[start:]
    if not items:
        return

    def name(i):
        kind, sid, text = items[i]
        label = sid or kind
        return f"{label} {text[:40]!r}" if text else label

    def prev_kind(i):
        return items[i - 1][0] if i > 0 else None

    def next_kind(i):
        return items[i + 1][0] if i + 1 < len(items) else None

    def next_page_break_heading(i):
        return (next_kind(i) == "heading"
                and HEADING_LEVELS.get(items[i + 1][1]) == 1)

    if items[0][0] == "blank":
        errors.append("body starts with a blank line")

    for i, (kind, sid, text) in enumerate(items):
        if kind == "blank":
            if text.strip():
                errors.append(f"blank line {i} is not empty: {text[:40]!r}")
            if prev_kind(i) == "blank":
                errors.append(f"two consecutive blank lines before {name(i + 1) if i + 1 < len(items) else 'end of body'}")
            if next_page_break_heading(i):
                errors.append(f"blank line before page-breaking H1 {name(i + 1)}")
            continue
        if kind == "heading":
            level = HEADING_LEVELS.get(sid, 1)
            if level > 1 and i > 0 and prev_kind(i) != "blank":
                errors.append(f"missing free line before heading {name(i)}")
            if (next_kind(i) is not None and next_kind(i) != "blank"
                    and not next_page_break_heading(i)):
                errors.append(f"missing free line after heading {name(i)}")
        elif kind == "figure":
            if i > 0 and prev_kind(i) != "blank":
                errors.append(f"missing free line before figure {i}")
            if not (i + 2 < len(items) and items[i + 1][0] == "blank"
                    and items[i + 2][0] == "caption"):
                errors.append(f"figure {i} must be followed by a free line and its caption")
        elif kind == "table_caption":
            if i > 0 and prev_kind(i) != "blank":
                errors.append(f"missing free line before table caption {i}")
            if not (i + 2 < len(items) and items[i + 1][0] == "blank"
                    and items[i + 2][0] == "table"):
                errors.append(f"table caption {i} must be followed by a free line and the table")
        elif kind == "table":
            if not (next_kind(i) in (None, "blank") or next_page_break_heading(i)):
                errors.append(f"missing free line after table {i}")
        elif kind == "caption":
            if not (next_kind(i) in (None, "blank") or next_page_break_heading(i)):
                errors.append(f"missing free line after caption {i}")
        elif kind == "code":
            if prev_kind(i) != "code":
                if i > 0 and prev_kind(i) != "blank":
                    errors.append(f"missing free line before listing {i}")
                if sid == "CodeLabel":
                    if not (i + 2 < len(items) and items[i + 1][0] == "blank"
                            and items[i + 2][0] == "code"):
                        errors.append(f"Файл label {i} must be followed by a free line and the code")
            if next_kind(i) != "code":
                if not (next_kind(i) in (None, "blank") or next_page_break_heading(i)):
                    errors.append(f"missing free line after listing {i}")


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
    expected = {
        "top": ("1134", "20 mm"),
        "bottom": ("1134", "20 mm"),
        "left": ("1701", "30 mm"),
        "right": ("851", "15 mm"),
        "header": ("720", "720 twips"),
        "footer": ("720", "720 twips"),
    }
    for s in sects:
        mar = s.find(qn("w:pgMar"))
        if mar is None:
            errors.append("sectPr without pgMar")
            continue
        for attr, (value, label) in expected.items():
            actual = mar.get(qn("w:" + attr))
            if actual != value:
                warnings.append(f"unexpected {attr} {actual} (expected {value} = {label})")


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



def _norm_pdf_text(text: str) -> str:
    return re.sub(r"\s+", "", text).replace("\u00ad", "")


def first_body_heading(doc) -> str:
    for p in doc.iter(qn("w:p")):
        st = p.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        sid = st.get(qn("w:val")) if st is not None else ""
        if sid in HEADING_LEVELS:
            text = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
            if text:
                return text
    return ""


def toc_body_start(doc):
    pages = []
    for p in doc.iter(qn("w:p")):
        st = p.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        sid = st.get(qn("w:val")) if st is not None else ""
        if sid not in ("TOC1", "TOC2", "TOC3"):
            continue
        text = "".join(t.text or "" for t in p.iter(qn("w:t")))
        m = re.match(r"^(.*?)(\d+)$", text)
        if m:
            page = int(m.group(2))
            if page > 0:
                pages.append(page)
    return min(pages) if pages else None


def body_margins_pt(doc):
    sects = list(doc.iter(qn("w:sectPr")))
    if not sects:
        return None
    mar = sects[-1].find(qn("w:pgMar"))
    if mar is None:
        return None
    vals = []
    for name in ("left", "right", "top", "bottom"):
        raw = mar.get(qn("w:" + name))
        if raw is None:
            return None
        vals.append(float(raw) / 20.0)
    return tuple(vals)


def measure_page_fills(pdf: Path, start: int, margins_pt, dpi: int = 72):
    import subprocess
    import tempfile
    from PIL import Image

    with tempfile.TemporaryDirectory(prefix="bntu-fill-") as tmp:
        prefix = Path(tmp) / "pg"
        result = subprocess.run(
            ["pdftoppm", "-png", "-gray", "-r", str(dpi), "-f", str(start),
             str(pdf), str(prefix)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or "pdftoppm failed")
        scale = dpi / 72.0
        fills = {}
        for img_path in sorted(Path(tmp).glob("pg-*.png")):
            try:
                page = int(img_path.stem.rsplit("-", 1)[1])
            except (IndexError, ValueError):
                continue
            im = Image.open(img_path).convert("L")
            w, h = im.size
            left = round(margins_pt[0] * scale)
            right = round(w - margins_pt[1] * scale)
            top = round(margins_pt[2] * scale)
            bottom = round(h - margins_pt[3] * scale)
            if right <= left or bottom <= top:
                continue
            crop = im.crop((left, top, right, bottom))
            mask = crop.point(lambda v: 255 if v < 200 else 0)
            bbox = mask.getbbox()
            fills[page] = (bbox[3] / float(crop.size[1])) if bbox else 0.0
        return fills


def figure_caption_texts(doc):
    body = doc.find(qn("w:body"))
    caps = []
    pending = False
    if body is None:
        return caps
    for el in body:
        if el.tag != qn("w:p"):
            continue
        st = el.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        sid = st.get(qn("w:val")) if st is not None else ""
        text = "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()
        if sid == "Figure":
            pending = True
        elif pending and sid == "Caption" and text:
            caps.append(text)
            pending = False
    return caps


def pdf_image_pages(pdf: Path):
    import subprocess
    result = subprocess.run(["pdfimages", "-list", str(pdf)],
                            capture_output=True, text=True)
    if result.returncode != 0:
        return None
    pages = []
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].isdigit() and parts[2] == "image":
            pages.append(int(parts[0]))
    return pages


def find_caption_pages(pdf: Path, captions):
    pages = pdf_text_pages(pdf)
    from toc import find_toc_end
    toc_end = find_toc_end(pages)
    norm = [_norm_pdf_text(p) for p in pages]
    found = {}
    for cap in captions:
        needle = _norm_pdf_text(cap)
        if not needle:
            continue
        page = None
        for idx in range(toc_end + 1, len(norm)):
            if needle in norm[idx]:
                page = idx + 1
                break
        if page is None:
            prefix = needle[:40]
            for idx in range(toc_end + 1, len(norm)):
                if prefix and prefix in norm[idx]:
                    page = idx + 1
                    break
        found[cap] = page
    return found


def check_layout(doc, pdf: Path, errors, warnings, min_fill: float = 0.75):
    """Check figure/caption pages and body-page fill on the rendered PDF."""
    try:
        pdf_page_count(pdf)
    except RenderError as exc:
        warnings.append(str(exc))
        return

    start = toc_body_start(doc)
    if start is None:
        first = first_body_heading(doc)
        if first:
            from toc import heading_pages
            try:
                found = heading_pages(pdf, [first])
            except RenderError:
                found = {}
            start = found.get(first)
    if start is None:
        start = 1

    if min_fill and min_fill > 0:
        margins = body_margins_pt(doc)
        if margins:
            try:
                fills = measure_page_fills(pdf, start, margins)
            except Exception as exc:
                warnings.append(f"page fill check failed: {exc}")
                fills = {}
            for page in sorted(fills):
                if fills[page] < min_fill:
                    warnings.append(
                        f"page {page} is {fills[page] * 100:.0f}% full "
                        f"(minimum {min_fill * 100:.0f}%)"
                    )

    caps = figure_caption_texts(doc)
    if caps:
        image_pages = pdf_image_pages(pdf)
        if image_pages is None:
            warnings.append("figure/caption page check skipped: pdfimages not available")
        elif len(image_pages) != len(caps):
            warnings.append(
                f"figure/caption page check skipped: {len(image_pages)} images "
                f"vs {len(caps)} figure captions"
            )
        else:
            try:
                caption_pages = find_caption_pages(pdf, caps)
            except RenderError as exc:
                caption_pages = {}
                warnings.append(str(exc))
            for cap, image_page in zip(caps, image_pages):
                caption_page = caption_pages.get(cap)
                if caption_page is None:
                    warnings.append(f"caption not found in PDF: {cap[:60]!r}")
                elif caption_page != image_page:
                    errors.append(
                        f"figure caption on page {caption_page} but its image is on "
                        f"page {image_page}: {cap[:60]!r}"
                    )

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a BNTU note DOCX.")
    parser.add_argument("docx", type=Path)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--styles-only", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--min-fill", type=float, default=0.75,
                        help="minimum body-page fill ratio (0 disables the fill check)")
    args = parser.parse_args()

    parts, _ = read_package(args.docx)
    errors: list[str] = []
    warnings: list[str] = []

    styles_root = etree.fromstring(parts["word/styles.xml"])
    check_styles(styles_root, errors, warnings)
    check_numbering(parts, errors, warnings)

    doc = etree.fromstring(parts["word/document.xml"])
    check_direct_formatting(doc, errors)
    check_headers(parts, errors)
    check_sections(doc, errors, warnings)
    if not args.styles_only:
        check_document(doc, errors, warnings)
        check_free_lines(doc, errors)
    if args.pdf and not args.styles_only:
        check_toc(doc, args.pdf, errors, warnings)
        check_layout(doc, args.pdf, errors, warnings, args.min_fill)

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

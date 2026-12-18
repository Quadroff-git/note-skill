"""Build a .docx from the parsed note model using the style-only template."""
from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from lxml import etree
from PIL import Image

import template_parts as tp
from model import (
    BibliographyList, BuildError, BulletList, Chapter, Code, Figure, Heading,
    Meta, OrderedList, Para, Table,
)
from numbering import Resolver, resolve, slugify
from ooxml import NS, E, W, qn, read_package, sub, text_run, write_package

EMU_PER_CM = 360000
TEXT_WIDTH_CM = 16.0
MAX_WIDTH_EMU = int(TEXT_WIDTH_CM * EMU_PER_CM)
MAX_HEIGHT_EMU = int(20.0 * EMU_PER_CM)

TOKEN_RE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|==.+?==|`[^`]+`)")


class Context:
    def __init__(self, meta: Meta, resolver: Resolver, base_dir: Path,
                 allow_unresolved: bool = False):
        self.meta = meta
        self.resolver = resolver
        self.base_dir = base_dir
        self.allow_unresolved = allow_unresolved
        self.media: dict[str, bytes] = {}
        self.rels: list[tuple[str, str, str]] = []
        self.image_index = 0
        self.docpr_index = 0

    # -------------------------- inline --------------------------
    def inline_runs(self, text: str):
        text = self.resolver.resolve_text(text, self.allow_unresolved)
        runs = []
        for part in TOKEN_RE.split(text):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                runs.append(text_run(part[2:-2], "Strong"))
            elif part.startswith("==") and part.endswith("==") and len(part) > 4:
                runs.append(text_run(part[2:-2], "DraftNote"))
            elif part.startswith("*") and part.endswith("*") and len(part) > 2:
                runs.append(text_run(part[1:-1], "Emphasis"))
            elif part.startswith("`") and part.endswith("`") and len(part) > 2:
                runs.append(text_run(part[1:-1], "CodeInline"))
            else:
                runs.append(text_run(part))
        return runs

    # -------------------------- images --------------------------
    def add_image(self, path: str, width_attr: str = "") -> tuple[str, int, int, str]:
        src = Path(path)
        if not src.is_absolute():
            src = (self.base_dir / src).resolve()
        if not src.exists():
            raise BuildError(f"image not found: {src}")
        try:
            img = Image.open(src)
            img.load()
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            data = buf.getvalue()
            px_w, px_h = img.size
        except Exception as exc:
            raise BuildError(f"cannot read image {src}: {exc}") from exc

        self.image_index += 1
        name = f"image{self.image_index}.png"
        self.media[f"word/media/{name}"] = data
        rid = f"rId{100 + self.image_index}"
        self.rels.append((rid, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                          f"media/{name}"))

        cx, cy = px_w * 9525, px_h * 9525
        if width_attr and width_attr.endswith("%"):
            try:
                pct = float(width_attr[:-1]) / 100.0
                cx = int(MAX_WIDTH_EMU * max(0.1, min(pct, 1.0)))
                cy = int(cx * px_h / px_w)
            except ValueError:
                pass
        scale = min(1.0, MAX_WIDTH_EMU / cx, MAX_HEIGHT_EMU / cy)
        cx, cy = max(1, int(cx * scale)), max(1, int(cy * scale))

        self.docpr_index += 1
        return rid, cx, cy, src.name


def make_p(style: str | None = None, runs=None, num_id: int | None = None,
           sectpr=None):
    p = W("p")
    ppr = W("pPr")
    if style:
        sub(ppr, "pStyle", **{"w:val": style})
    if num_id is not None:
        num = sub(ppr, "numPr")
        sub(num, "ilvl", **{"w:val": "0"})
        sub(num, "numId", **{"w:val": str(num_id)})
    if sectpr is not None:
        ppr.append(sectpr)
    if len(ppr):
        p.append(ppr)
    for r in runs or []:
        p.append(r)
    return p


def image_run(rid: str, cx: int, cy: int, name: str, docpr_id: int):
    r = W("r")
    drawing = sub(r, "drawing")
    inline = sub(drawing, "wp:inline", **{
        "distT": "0", "distB": "0", "distL": "0", "distR": "0",
    })
    sub(inline, "wp:extent", **{"cx": str(cx), "cy": str(cy)})
    sub(inline, "wp:effectExtent", **{"l": "0", "t": "0", "r": "0", "b": "0"})
    sub(inline, "wp:docPr", **{"id": str(docpr_id), "name": name, "descr": name})
    frame = sub(inline, "wp:cNvGraphicFramePr")
    sub(frame, "a:graphicFrameLocks", **{"noChangeAspect": "1"})
    graphic = sub(inline, "a:graphic")
    gdata = sub(graphic, "a:graphicData", **{
        "uri": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    })
    pic = sub(gdata, "pic:pic")
    nv = sub(pic, "pic:nvPicPr")
    sub(nv, "pic:cNvPr", **{"id": str(docpr_id), "name": name})
    cnpic = sub(nv, "pic:cNvPicPr")
    sub(cnpic, "a:picLocks", **{"noChangeAspect": "1", "noChangeArrowheads": "1"})
    blip = sub(pic, "pic:blipFill")
    sub(blip, "a:blip", **{"r:embed": rid})
    stretch = sub(blip, "a:stretch")
    sub(stretch, "a:fillRect")
    sp = sub(pic, "pic:spPr", **{"bwMode": "auto"})
    xfrm = sub(sp, "a:xfrm")
    sub(xfrm, "a:off", **{"x": "0", "y": "0"})
    sub(xfrm, "a:ext", **{"cx": str(cx), "cy": str(cy)})
    geom = sub(sp, "a:prstGeom", **{"prst": "rect"})
    sub(geom, "a:avLst")
    sub(sp, "a:noFill")
    return r


def cover_paras(meta: Meta):
    paras = []
    for key in ("ministry", "university", "faculty", "department"):
        val = str(meta.get(key, "")).strip()
        if val:
            paras.append(make_p("TitleOrg", [text_run(val)]))
    paras.append(make_p("TitleType", [text_run(meta.document_type.upper())]))
    if meta.get("discipline"):
        paras.append(make_p("TitleDiscipline", [text_run(f"по дисциплине: «{meta.get('discipline')}»")]))
    if meta.get("topic"):
        paras.append(make_p("TitleTopic", [text_run(f"на тему: «{meta.get('topic')}»")]))
    group = str(meta.get("group", "")).strip()
    student = str(meta.get("student", "")).strip()
    executor = "Выполнил:"
    if group:
        executor += f" ст. гр. {group}"
    if student:
        executor += f" {student}"
    paras.append(make_p("TitleExecutor", [text_run(executor)]))
    label = str(meta.get("supervisor_label", "Руководитель")).strip()
    title = str(meta.get("supervisor_title", "")).strip()
    supervisor = str(meta.get("supervisor", "")).strip()
    if supervisor:
        line = f"{label}:"
        if title:
            line += f" {title}"
        line += f" {supervisor}"
        paras.append(make_p("TitleDate", [text_run(line)]))
    dates = meta.get("dates") or []
    if isinstance(dates, str):
        dates = [dates]
    for line in dates:
        if str(line).strip():
            paras.append(make_p("TitleDate", [text_run(str(line).strip())]))
    city = str(meta.get("city", "Минск")).strip()
    year = str(meta.get("year", "")).strip()
    paras.append(make_p("TitleCity", [text_run(f"{city} {year}".strip())]))
    return paras


def note_paras(meta: Meta):
    paras = []
    first = True
    for key in ("university", "department"):
        val = str(meta.get(key, "")).strip()
        if val:
            paras.append(make_p("NoteOrgFirst" if first else "NoteOrg", [text_run(val)]))
            first = False
    if not paras:
        paras.append(make_p("NoteOrgFirst", []))
        first = False
    paras.append(make_p("NoteTitle", [text_run("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА")]))
    paras.append(make_p("NoteSubtitle", [text_run(f"к {meta.project_word}")]))
    if meta.get("discipline"):
        paras.append(make_p("NoteDiscipline", [text_run(f"по дисциплине «{meta.get('discipline')}»")]))
    if meta.get("topic"):
        paras.append(make_p("NoteTopic", [text_run(f"Тема: «{meta.get('topic')}»")]))
    student = str(meta.get("student", "")).strip()
    if student:
        paras.append(make_p("NoteExecutor", [text_run(f"Исполнитель: {student}")]))
    course = str(meta.get("course", "")).strip()
    group = str(meta.get("group", "")).strip()
    course_line = "Студент"
    if course:
        course_line += f" {course} курса"
    if group:
        course_line += f" {group} группы"
    if course or group:
        paras.append(make_p("NoteExecutorLine", [text_run(course_line)]))
    title = str(meta.get("supervisor_title", "")).strip()
    supervisor = str(meta.get("supervisor", "")).strip()
    if supervisor:
        line = "Руководитель:"
        if title:
            line += f" {title}"
        line += f" {supervisor}"
        paras.append(make_p("NoteExecutorLine", [text_run(line)]))
    city = str(meta.get("city", "Минск")).strip()
    year = str(meta.get("year", "")).strip()
    paras.append(make_p("NoteCity", [text_run(f"{city} {year}".strip())]))
    return paras


def toc_paras(meta: Meta, headings: list[Heading], pages: dict[str, int] | None):
    if not headings:
        return []
    out = [make_p("TOCHeading", [text_run(str(meta.get("toc_title", "СОДЕРЖАНИЕ")))])]
    entries = []
    for h in headings:
        page = str(pages.get(h.text, "00")) if pages else "00"
        entries.append((h, page))
    for idx, (h, page) in enumerate(entries):
        runs = []
        if idx == 0:
            r = W("r"); sub(r, "fldChar", **{"w:fldCharType": "begin"}); runs.append(r)
            r = W("r")
            it = W("instrText", **{"xml:space": "preserve"})
            it.text = ' TOC \\o "1-3" \\h \\z \\u '
            r.append(it); runs.append(r)
            r = W("r"); sub(r, "fldChar", **{"w:fldCharType": "separate"}); runs.append(r)
        runs.append(text_run(h.text))
        r = W("r"); r.append(W("tab")); runs.append(r)
        runs.append(text_run(page))
        if idx == len(entries) - 1:
            r = W("r"); sub(r, "fldChar", **{"w:fldCharType": "end"}); runs.append(r)
        out.append(make_p(f"TOC{min(h.level, 3)}", runs))
    return out


def make_sectpr(header_rid: str, top: int, header: int, bottom: int):
    s = W("sectPr")
    sub(s, "headerReference", **{"w:type": "default", "r:id": header_rid})
    sub(s, "type", **{"w:val": "nextPage"})
    sub(s, "pgSz", **{"w:w": "11906", "w:h": "16838"})
    sub(s, "pgMar", **{
        "w:top": str(top), "w:right": "851", "w:bottom": str(bottom),
        "w:left": "1701", "w:header": str(header), "w:footer": "720", "w:gutter": "0",
    })
    sub(s, "pgNumType", **{"w:fmt": "decimal"})
    sub(s, "docGrid", **{"w:type": "default", "w:linePitch": "100", "w:charSpace": "0"})
    return s


def code_paragraph(text: str, style: str = "CodeBlock"):
    """A code listing as one paragraph; line breaks keep it together."""
    lines = [ln.expandtabs(4) for ln in text.split("\n")]
    runs = []
    for idx, ln in enumerate(lines):
        if idx:
            br = W("r")
            br.append(W("br"))
            runs.append(br)
        if ln:
            runs.append(text_run(ln))
    return make_p(style, runs)


def emit_heading(h: Heading):
    style = "Heading1Structural" if h.kind in ("structural", "appendix") else f"Heading{h.level}"
    return make_p(style, [text_run(h.text)])


def blank_line(keep: bool = False):
    """An empty paragraph that stands for the методичка's free line."""
    return make_p("BlankLineKeep" if keep else "BlankLine", [])


def is_page_break_heading(block) -> bool:
    """Level-1 headings start a new page and never get a free line before them."""
    return isinstance(block, Heading) and block.level == 1


def separator_style(prev, block) -> str | None:
    """Return the blank-line style for the boundary before ``block``, if any.

    One free line separates text from a following (sub)section heading, and
    figures, tables, and listings from the surrounding text.  A page-breaking
    H1 already starts a new page; the first block and the end of the body get
    no blank line.
    """
    if prev is None or is_page_break_heading(block):
        return None
    if isinstance(block, Heading):
        return "BlankLine"
    if isinstance(block, (Figure, Table, Code)):
        return "BlankLine"
    if isinstance(prev, (Figure, Table, Code)):
        return "BlankLine"
    return None


def emit_list(items: list[str], ctx: Context, num_id: int, style: str = "ListParagraph"):
    out = []
    for item in items:
        out.append(make_p(style, ctx.inline_runs(item), num_id=num_id))
    return out


def emit_table(t: Table, ctx: Context):
    if not t.rows:
        raise BuildError(f"table at line {t.line} has no rows")
    if t.caption.lower().startswith("таблица"):
        raise BuildError(f"table caption at line {t.line} must not contain the word 'Таблица'; "
                         "the builder adds the number and label automatically")
    caption = f"Таблица {t.number} — {t.caption}" if t.number else f"Таблица — {t.caption}"
    out = [make_p("TableCaption", ctx.inline_runs(caption)), blank_line(keep=True)]
    rows = t.rows
    ncols = max(len(r) for r in rows)
    width = 9070
    colw = width // ncols
    widths = [colw] * ncols
    widths[-1] += width - sum(widths)

    tbl = W("tbl")
    tblpr = sub(tbl, "tblPr")
    sub(tblpr, "tblStyle", **{"w:val": "BNTUTable"})
    sub(tblpr, "tblW", **{"w:w": str(width), "w:type": "dxa"})
    sub(tblpr, "tblLook", **{
        "w:firstRow": "1", "w:lastRow": "0", "w:firstColumn": "0",
        "w:lastColumn": "0", "w:noHBand": "0", "w:noVBand": "1", "w:val": "04A0",
    })
    grid = sub(tbl, "tblGrid")
    for w in widths:
        sub(grid, "gridCol", **{"w:w": str(w)})
    for ri, row in enumerate(rows):
        tr = sub(tbl, "tr")
        trpr = sub(tr, "trPr")
        sub(trpr, "cantSplit")
        if ri == 0:
            sub(trpr, "tblHeader")
        for ci in range(ncols):
            tc = sub(tr, "tc")
            tcpr = sub(tc, "tcPr")
            sub(tcpr, "tcW", **{"w:w": str(widths[ci]), "w:type": "dxa"})
            text = row[ci] if ci < len(row) else ""
            style = "TableHeader" if ri == 0 else "TableText"
            tc.append(make_p(style, ctx.inline_runs(text) if text else []))
    out.append(tbl)
    return out


def emit_block(block, ctx: Context):
    if isinstance(block, Heading):
        return [emit_heading(block)]
    if isinstance(block, Para):
        return [make_p("BodyText", ctx.inline_runs(block.text))]
    if isinstance(block, BulletList):
        return emit_list(block.items, ctx, 1)
    if isinstance(block, OrderedList):
        return emit_list(block.items, ctx, 2)
    if isinstance(block, BibliographyList):
        return emit_list(block.items, ctx, 3, "Bibliography")
    if isinstance(block, Figure):
        if not block.number:
            raise BuildError(f"figure at line {block.line} has no number")
        if block.caption.lower().startswith("рисунок"):
            raise BuildError(f"figure caption at line {block.line} must not contain the word 'Рисунок'; "
                             "the builder adds the number and label automatically")
        rid, cx, cy, name = ctx.add_image(block.path, block.width)
        ctx.docpr_index += 1
        img = image_run(rid, cx, cy, name, ctx.docpr_index)
        return [
            make_p("Figure", [img]),
            blank_line(keep=True),
            make_p("Caption", ctx.inline_runs(f"Рисунок {block.number} — {block.caption}")),
        ]
    if isinstance(block, Code):
        out = []
        if block.file_label:
            out.append(make_p("CodeLabel", [text_run(f"Файл {block.file_label}")]))
            out.append(blank_line(keep=True))
        # One paragraph with line breaks: keepLines keeps a listing that fits
        # on one page together, while a longer one still splits naturally.
        style = "CodeBlockKeep" if block.caption else "CodeBlock"
        out.append(code_paragraph(block.text, style))
        if block.caption:
            if block.caption.lower().startswith("рисунок"):
                raise BuildError(f"listing caption at line {block.line} must not contain the word 'Рисунок'")
            out.append(blank_line(keep=True))
            out.append(make_p("Caption", ctx.inline_runs(f"Рисунок {block.number} — {block.caption}")))
        return out
    if isinstance(block, Table):
        return emit_table(block, ctx)
    raise TypeError(f"unknown block {type(block)!r}")


def core_xml(meta: Meta) -> bytes:
    def esc(v):
        return escape(str(v or ""))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="{NS['cp']}" xmlns:dc="{NS['dc']}" xmlns:dcterms="{NS['dcterms']}" xmlns:xsi="{NS['xsi']}">
  <dc:title>{esc(meta.get('topic'))}</dc:title>
  <dc:subject>{esc(meta.get('discipline'))}</dc:subject>
  <dc:creator>{esc(meta.get('student'))}</dc:creator>
  <cp:lastModifiedBy>{esc(meta.get('student'))}</cp:lastModifiedBy>
  <dc:language>ru-RU</dc:language>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>'''.encode("utf-8")


def parse_document_rels(data: bytes):
    root = etree.fromstring(data)
    return root


def add_image_rels(rels_root, ctx: Context):
    used = set()
    for rel in rels_root:
        rid = rel.get("Id")
        if rid:
            used.add(rid)
    n = 100
    for rid, rtype, target in ctx.rels:
        while rid in used:
            n += 1
            rid = f"rId{n}"
        used.add(rid)
        rel = etree.SubElement(rels_root, "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
        rel.set("Id", rid)
        rel.set("Type", rtype)
        rel.set("Target", target)
    # image runs were built with the original rId; remap if a collision occurred.
    return


def build_docx(meta: Meta, chapters: list[Chapter], project_dir: Path,
               template: Path, output: Path, selected: list[str] | None = None,
               include_toc: bool = True, pages: dict[str, int] | None = None,
               allow_unresolved: bool = False, front_only: bool = False,
               front_matter: bool = True) -> list[str]:
    resolver = resolve(chapters)
    warnings = list(resolver.warnings)

    def selected_chapter(ch: Chapter) -> bool:
        if not selected:
            return True
        names = {ch.slug, ch.path.stem, ch.slug.split("-", 1)[-1]}
        return bool(names & set(selected))

    if front_only:
        chosen: list[Chapter] = []
    elif selected:
        chosen = [ch for ch in chapters if selected_chapter(ch)]
    else:
        chosen = list(chapters)
    if not chosen and not front_only:
        raise BuildError(f"no chapters matched --only {selected}")

    ctx = Context(meta, resolver, project_dir, allow_unresolved)
    body = []

    section1 = (cover_paras(meta) + note_paras(meta)) if front_matter else []
    toc_chapters = chapters if front_only else chosen
    headings = [b for ch in toc_chapters for b in ch.blocks if isinstance(b, Heading)]
    if front_matter and include_toc:
        section1 += toc_paras(meta, headings, pages)
    if front_only:
        body.extend(section1)
        body.append(make_sectpr("rId4", top=1134, header=720, bottom=1134))
    else:
        if section1:
            sect1 = make_sectpr("rId4", top=1134, header=720, bottom=1134)
            last = section1[-1]
            ppr = last.find(qn("w:pPr"))
            if ppr is None:
                ppr = W("pPr"); last.insert(0, ppr)
            ppr.append(sect1)
            body.extend(section1)
        blocks = [block for ch in chosen for block in ch.blocks]
        prev = None
        for i, block in enumerate(blocks):
            style = separator_style(prev, block)
            if style:
                body.append(make_p(style, []))
            body.extend(emit_block(block, ctx))
            if isinstance(block, Heading):
                nxt = blocks[i + 1] if i + 1 < len(blocks) else None
                if (nxt is not None and not is_page_break_heading(nxt)
                        and separator_style(block, nxt) is None):
                    body.append(make_p("BlankLine", []))
            prev = block
        body.append(make_sectpr("rId5", top=1134, header=720, bottom=1134))

    root = etree.Element(qn("w:document"), nsmap={
        "w": NS["w"], "r": NS["r"], "wp": NS["wp"], "a": NS["a"], "pic": NS["pic"],
    })
    body_el = sub(root, "w:body")
    for el in body:
        body_el.append(el)
    doc_bytes = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    parts, order = read_package(template)
    parts["word/document.xml"] = doc_bytes
    parts["word/header2.xml"] = tp.header_xml(meta.header_name)
    parts["word/header1.xml"] = tp.empty_header_xml()
    parts["docProps/core.xml"] = core_xml(meta)

    rels_name = "word/_rels/document.xml.rels"
    rels_root = parse_document_rels(parts[rels_name])
    # assign image relationships deterministically and rebuild image runs? image runs already
    # used rId{100+i}; template uses rId1..7, so there is no collision.
    for rid, rtype, target in ctx.rels:
        rel = etree.SubElement(rels_root, "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
        rel.set("Id", rid)
        rel.set("Type", rtype)
        rel.set("Target", target)
    parts[rels_name] = etree.tostring(rels_root, xml_declaration=True, encoding="UTF-8", standalone=True)
    parts.update(ctx.media)
    write_package(output, parts, order)
    return warnings

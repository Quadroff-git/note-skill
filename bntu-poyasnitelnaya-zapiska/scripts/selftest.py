#!/usr/bin/env python3
"""Smoke/golden test for the BNTU note skill."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from lxml import etree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ooxml import NS, qn, read_package, write_package
from render import RenderError, render


ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(*args, expect: int = 0):
    result = subprocess.run([PY, *map(str, args)], cwd=ROOT, text=True, capture_output=True)
    if result.returncode != expect:
        raise AssertionError(
            f"command {' '.join(map(str, args))} returned {result.returncode}, expected {expect}\n"
            f"{result.stdout}\n{result.stderr}"
        )
    return result


def docx_text(path: Path) -> str:
    parts, _ = read_package(path)
    doc = etree.fromstring(parts["word/document.xml"])
    return "\n".join(t.text or "" for t in doc.iter(qn("w:t")))


def style_size(path: Path, style_id: str) -> str | None:
    parts, _ = read_package(path)
    root = etree.fromstring(parts["word/styles.xml"])
    for st in root.findall(qn("w:style")):
        if st.get(qn("w:styleId")) == style_id:
            sz = st.find(qn("w:rPr") + "/" + qn("w:sz"))
            return sz.get(qn("w:val")) if sz is not None else None
    return None


def direct_size_count(path: Path) -> int:
    parts, _ = read_package(path)
    doc = etree.fromstring(parts["word/document.xml"])
    return len(doc.findall(".//" + qn("w:r") + "/" + qn("w:rPr") + "/" + qn("w:sz")))


def blank_line_count(path: Path) -> int:
    parts, _ = read_package(path)
    doc = etree.fromstring(parts["word/document.xml"])
    styles = [st.get(qn("w:val")) for st in doc.iter(qn("w:pStyle"))]
    return sum(styles.count(s) for s in ("BlankLine", "BlankLineKeep"))


def strip_blank_lines(src: Path, dst: Path) -> int:
    parts, order = read_package(src)
    doc = etree.fromstring(parts["word/document.xml"])
    body = doc.find(qn("w:body"))
    removed = 0
    for p in list(body.findall(qn("w:p"))):
        st = p.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        if st is not None and st.get(qn("w:val")) in ("BlankLine", "BlankLineKeep"):
            body.remove(p)
            removed += 1
    parts["word/document.xml"] = etree.tostring(
        doc, xml_declaration=True, encoding="UTF-8", standalone=True
    )
    write_package(dst, parts, order)
    return removed


def main() -> int:
    build = ROOT / "scripts/build.py"
    render_py = ROOT / "scripts/render.py"
    validate = ROOT / "scripts/validate.py"
    style_edit = ROOT / "scripts/style_edit.py"
    example_project = ROOT / "assets" / "example"
    example_docx = ROOT / "assets" / "example.docx"

    with tempfile.TemporaryDirectory(prefix="bntu-selftest-") as tmp:
        tmp = Path(tmp)
        out = tmp / "example.docx"
        run(build, example_project, "-o", out)
        print("ok: example build")
        run(validate, out)
        print("ok: example validate (no PDF)")
        info = render(out, tmp / "render")
        run(validate, out, "--pdf", info["pdf"])
        print(f"ok: example render ({info['page_count']} pages) and TOC check")
        if info["page_count"] < 5:
            raise AssertionError("example rendered fewer than 5 pages")

        # no direct formatting
        if direct_size_count(out) != 0:
            raise AssertionError("example contains direct run sizes")

        # free lines and uppercase numbered H1
        if "1 ОБЗОР СОСТОЯНИЯ ВОПРОСА" not in docx_text(out):
            raise AssertionError("numbered H1 heading is not uppercase")
        if blank_line_count(out) == 0:
            raise AssertionError("example has no BlankLine paragraphs")
        print("ok: free lines inserted and numbered H1 uppercase")

        broken = tmp / "no-blanks.docx"
        if strip_blank_lines(out, broken) == 0:
            raise AssertionError("no free lines to strip")
        run(validate, broken, expect=1)
        print("ok: validator rejects missing free lines")

        # style propagation: change BodyText to 15 pt, rebuild, verify style + no direct sizes
        template = tmp / "template.docx"
        shutil.copy(ROOT / "assets" / "template.docx", template)
        run(style_edit, template, "BodyText", "--size", "15", "--line", "1.2")
        styled = tmp / "styled.docx"
        run(build, example_project, "-o", styled, "--template", template, "--no-pdf")
        if style_size(styled, "BodyText") != "30":
            raise AssertionError("BodyText style did not change to 15 pt")
        if direct_size_count(styled) != 0:
            raise AssertionError("style change introduced direct run sizes")
        print("ok: single-style change propagates with no direct formatting")

        # chapter preview
        preview = tmp / "design.docx"
        run(build, example_project, "--only", "design", "-o", preview, "--preview")
        text = docx_text(preview)
        if "3 ПРОЕКТИРОВАНИЕ ПРИЛОЖЕНИЯ" not in text or "ВВЕДЕНИЕ" in text:
            raise AssertionError("chapter preview did not isolate the design chapter")
        if "TOC" in text:
            raise AssertionError("chapter preview unexpectedly contains a TOC")
        print("ok: chapter preview isolates one chapter and keeps numbering")

        # front matter only
        front = tmp / "front.docx"
        run(build, example_project, "--only", "front", "-o", front, "--preview")
        parts, _ = read_package(front)
        doc = etree.fromstring(parts["word/document.xml"])
        body_styles = [st.get(qn("w:val")) for st in doc.iter(qn("w:pStyle"))]
        if "ПОЯСНИТЕЛЬНАЯ ЗАПИСКА" not in docx_text(front):
            raise AssertionError("front-only build has no note sheet")
        if "BodyText" in body_styles:
            raise AssertionError("front-only build unexpectedly contains body text")
        print("ok: front-matter-only build")

        # error cases
        cases = tmp / "cases"
        cases.mkdir()
        (cases / "_meta.yaml").write_text(
            (example_project / "_meta.yaml").read_text(encoding="utf-8"), encoding="utf-8"
        )
        (cases / "01-test.md").write_text(
            "# 1 Тест\n\n![Нет картинки](images/missing.png){#fig:missing}\n", encoding="utf-8"
        )
        run(build, cases, "-o", tmp / "bad.docx", "--no-pdf", expect=2)
        print("ok: missing image fails")

        (cases / "01-test.md").write_text("# 1 Тест\n\n# 3 Пропуск\n", encoding="utf-8")
        run(build, cases, "-o", tmp / "bad.docx", "--no-pdf", expect=2)
        print("ok: heading numbering gap fails")

        (cases / "01-test.md").write_text("# 1 Тест\n\n==TODO: дописать==\n", encoding="utf-8")
        run(build, cases, "-o", tmp / "bad.docx", "--no-pdf", expect=2)
        print("ok: draft marker fails a final build")

        (cases / "01-test.md").write_text("# 1 Тест\n\n$$x=1$$\n", encoding="utf-8")
        run(build, cases, "-o", tmp / "bad.docx", "--no-pdf", expect=2)
        print("ok: formula block fails with a clear error")

    print("all selftests passed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)

#!/usr/bin/env python3
"""Build a DOCX from a note project or a single Markdown file."""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_writer import build_docx
from markdown_parser import load_project
from model import BuildError, Heading
from render import RenderError, convert_to_pdf
from toc import heading_pages

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = ROOT / "assets" / "template.docx"

REQUIRED = ["topic", "discipline", "student", "group", "supervisor", "year"]
PLACEHOLDERS = {
    "topic": "[Тема]",
    "discipline": "[Дисциплина]",
    "student": "[ФИО]",
    "student_full": "[ФИО полностью]",
    "group": "[группа]",
    "course": "[курс]",
    "supervisor": "[Руководитель]",
    "year": "[год]",
}


def prepare_meta(meta, allow_placeholders: bool) -> list[str]:
    missing = [k for k in REQUIRED if not str(meta.get(k, "")).strip()]
    if missing and not allow_placeholders:
        raise BuildError(
            "missing required metadata: " + ", ".join(missing)
            + ". Fill _meta.yaml or pass --allow-placeholders."
        )
    if allow_placeholders:
        for key in missing:
            meta.raw[key] = PLACEHOLDERS.get(key, f"[{key}]")
    return missing


def draft_markers(chapters) -> list[str]:
    found = []
    for ch in chapters:
        for block in ch.blocks:
            values = []
            for attr in ("text", "caption", "file_label"):
                values.append(getattr(block, attr, ""))
            values.extend(getattr(block, "items", []) or [])
            for value in values:
                if "==TODO" in str(value):
                    found.append(f"{ch.path.name}: {str(value)[:60]}")
    return found


def toc_headings(chapters, chosen, front_only: bool):
    source = chapters if front_only else chosen
    return [b for ch in source for b in ch.blocks if isinstance(b, Heading)]


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a BNTU note DOCX.")
    parser.add_argument("project", type=Path, help="project directory or single .md file")
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--only", action="append", default=[],
                        help="chapter slug/filename, or 'front' for front matter only")
    parser.add_argument("--preview", action="store_true",
                        help="chapter preview: no TOC, placeholders and unresolved refs allowed")
    parser.add_argument("--with-front-matter", action="store_true",
                        help="include cover/note sheet/TOC in a preview")
    parser.add_argument("--no-toc", action="store_true")
    parser.add_argument("--no-pdf", action="store_true", help="skip TOC page computation")
    parser.add_argument("--allow-placeholders", action="store_true")
    args = parser.parse_args()

    try:
        meta, chapters, files = load_project(args.project)
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    allow = args.preview or args.allow_placeholders
    try:
        missing = prepare_meta(meta, allow)
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not allow:
        drafts = draft_markers(chapters)
        if drafts:
            print("error: draft markers remain; remove ==TODO:== or pass --allow-placeholders/preview:", file=sys.stderr)
            for d in drafts[:10]:
                print("  " + d, file=sys.stderr)
            return 2

    selected = list(args.only)
    front_only = "front" in selected
    selected = [s for s in selected if s != "front"]
    project_dir = args.project.parent if args.project.is_file() else args.project
    front_matter = front_only or not args.preview or args.with_front_matter
    include_toc = (not args.no_toc) and front_matter and (not args.preview or front_only or args.with_front_matter)

    def chosen_chapters():
        if not selected:
            return list(chapters)
        out = []
        for ch in chapters:
            names = {ch.slug, ch.path.stem, ch.slug.split("-", 1)[-1]}
            if names & set(selected):
                out.append(ch)
        return out

    chosen = chosen_chapters()
    if selected and not chosen:
        print(f"error: no chapters matched --only {selected}", file=sys.stderr)
        return 2

    try:
        warnings = build_docx(
            meta, chapters, project_dir, args.template, args.output,
            selected=selected or None, include_toc=include_toc, pages=None,
            allow_unresolved=allow, front_only=front_only, front_matter=front_matter,
        )
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if include_toc and not args.no_pdf and not front_only:
        try:
            with tempfile.TemporaryDirectory(prefix="bntu-toc-") as tmp:
                pdf = convert_to_pdf(args.output, Path(tmp))
                headings = toc_headings(chapters, chosen, front_only=False)
                pages = heading_pages(pdf, [h.text for h in headings])
            warnings = build_docx(
                meta, chapters, project_dir, args.template, args.output,
                selected=selected or None, include_toc=True, pages=pages,
                allow_unresolved=allow, front_only=False, front_matter=front_matter,
            )
            found = len(pages)
            if found < len(headings):
                warnings.append(
                    f"TOC page map found {found}/{len(headings)} headings; "
                    "check the TOC after rendering."
                )
        except RenderError as exc:
            warnings.append(f"TOC page numbers are placeholders: {exc}")
    elif include_toc and not front_only:
        warnings.append("TOC page numbers are placeholders (--no-pdf).")

    for m in missing:
        warnings.append(f"placeholder used for missing metadata: {m}")
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

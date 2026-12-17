# BNTU «Пояснительная записка» skill

A reusable skill for generating Russian БНТУ course work in `.docx`: title pages, explanatory-note sheet, СОДЕРЖАНИЕ, headings, figures, code listings, tables, bibliography, and appendices.

## What is inside

- `SKILL.md` — the skill instructions.
- `assets/template.docx` — named styles, numbering, headers, page setup. This is the style source.
- `assets/example/` — a chaptered demo project; `assets/example.docx` is the assembled reference.
- `scripts/` — builder, scaffold, renderer, validator, style editor, self-test.
- `references/` — formatting, style catalog, workflow, structure, writing style, input format, checklist.

## Requirements

- Python 3.10+ with `lxml`, `PyYAML`, `Pillow`.
- LibreOffice for PDF/PNG preview and TOC page computation.
- Poppler utilities (`pdfinfo`, `pdftotext`, `pdftoppm`).
- Times New Roman and Courier New fonts (installed here via `msttcorefonts`).

`render.py` finds LibreOffice via `$LIBREOFFICE_PATH`, `libreoffice`, `/opt/libreoffice26.8/program/soffice`, or `soffice`.

## Quick start

```bash
cd bntu-poyasnitelnaya-zapiska
python scripts/init_project.py my-note --skeleton project
# edit my-note/_meta.yaml and my-note/01-intro.md ...
python scripts/build.py my-note --only intro -o build/intro.docx --preview
python scripts/render.py build/intro.docx --outdir build/intro
python scripts/build.py my-note -o build/note.docx
python scripts/render.py build/note.docx --outdir build/note
python scripts/validate.py build/note.docx --pdf build/note/note.pdf
```

## Build the shipped example

```bash
python scripts/build.py assets/example -o assets/example.docx
python scripts/render.py assets/example.docx --outdir assets/example-render
python scripts/validate.py assets/example.docx --pdf assets/example-render/example.pdf
```

## Change formatting in one place

```bash
python scripts/list_styles.py assets/template.docx
python scripts/style_edit.py assets/template.docx BodyText --size 15 --line 1.25
python scripts/build.py assets/example -o assets/example.docx
```

Every paragraph using `BodyText` updates; the content contains no direct formatting. The validator rejects direct formatting.

## Install for future sessions

The skill is a normal folder. Symlink or copy it into the DSH skills directory:

```bash
ln -s "$PWD" ~/.dsh/skills/bntu-poyasnitelnaya-zapiska
# or
cp -r . ~/.dsh/skills/bntu-poyasnitelnaya-zapiska
```

It is not in the current session's skill catalog until installed.

## Known limits

- No formulas (OMML); `$$...$$` is a build error.
- No `[x]` citations (deliberate v1 choice).
- No assignment sheet, no ГОСТ title blocks.
- No landscape pages, merged table cells, nested lists, or DOCX round-trip edits.
- Margins follow the new example (30/15/20 mm; right is 15 mm, not the методичка's 10 mm). Body line spacing is 1.15, not 1.25. See `references/formatting.md` for the deviations and how to change them.

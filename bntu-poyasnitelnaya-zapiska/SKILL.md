---
name: bntu-poyasnitelnaya-zapiska
description: "Use this skill whenever the user asks for a Russian «пояснительная записка», курсовая работа, курсовой проект, записка к курсовой/курсовому, or a БНТУ/КСИС/РПВС/ОАиП document in Word. It builds a correctly formatted .docx from Markdown with title pages, explanatory-note sheet, СОДЕРЖАНИЕ, headings, figures, code listings, tables, bibliography, and appendices. It supports one-shot generation and close-in chapter-by-chapter collaboration, and enforces named Word styles so a formatting change is a single style edit. Trigger even if the user only says 'сделай записку', 'оформи курсовую', 'нужен docx по методичке', or sends code/screenshots with a topic."
---

# BNTU «Пояснительная записка» authoring

This skill turns a topic, source code, screenshots, and a short brief into a formatted Russian `.docx` for БНТУ course work. The source of truth is a small Markdown project; the builder owns formatting, numbering, captions, the TOC, and the title pages.

## Non-negotiables

- **Markdown is the source of truth.** Do not hand-format the DOCX. If the user edits the DOCX during review, port the requested change into the Markdown and rebuild.
- **Styles only.** Every content element uses a named style from `assets/template.docx`. Never use toolbar font/size/indent/spacing/borders/shading. The validator rejects direct formatting. A formatting change is one edit to one style.
- **No invented facts.** Never invent a student name, group, supervisor, date, or source. Use visible placeholders only in previews; ask once for missing metadata.
- **No formulas and no `[x]` citations in v1.** They are deliberate scope limits. If the assignment needs them, say so before starting; do not silently fake them.
- **No assignment sheet, no ГОСТ title blocks.** Also deliberate; do not add them unless the user asks and the scope is agreed.

## Quick start

```bash
# 1. scaffold a project (or copy assets/example/)
python scripts/init_project.py my-note --skeleton project

# 2. fill _meta.yaml and the chapter files
#    edit 01-intro.md, 02-review.md, ...

# 3. preview one chapter (no cover/TOC, provisional page numbers)
python scripts/build.py my-note --only review --preview -o build/review.docx
python scripts/render.py build/review.docx --outdir build/review

# 4. assemble, compute the TOC, validate, render
python scripts/build.py my-note -o build/note.docx
python scripts/render.py build/note.docx --outdir build/note
python scripts/validate.py build/note.docx --pdf build/note/note.pdf
```

Show the rendered PNG pages to the user, not just the DOCX. The first page of a preview is not the final cover; say that page numbers and TOC are provisional.

## Workflows

### One-shot

Use when the user gives a complete brief and wants the document without chapter reviews.

1. Read the assignment, code, and screenshots.
2. Ask once for missing metadata (topic, discipline, student, group, supervisor, year, document type).
3. Write the full Markdown project or a single `.md` file.
4. Build, render, inspect, validate, fix.
5. Deliver the DOCX and the PDF preview.

### Chapter by chapter

Use for long documents or when the user wants to review as you go. Full protocol in `references/workflow.md`.

1. **Outline first.** Propose H1/H2 headings with 1–2 line content notes. Get approval.
2. **Scaffold.** Run `init_project.py`, fill `_meta.yaml`, create chapter stubs.
3. **Per chapter:** propose 3–5 bullets, write the chapter, build with `--only <slug> --preview`, render, show pages, ask 2–3 targeted questions, revise.
4. Record agreed terms/facts in `decisions.md`.
5. **Assemble** only after the chapters are approved. Build full, compute the TOC, validate, render the whole document.
6. Deliver.

Do not write all chapters before showing the first one. Close-in work means short feedback loops.

## Project layout

```
my-note/
├── _meta.yaml
├── outline.md
├── 01-intro.md
├── 02-review.md
├── ...
├── images/
├── decisions.md        # optional, ignored by the builder
└── build/
```

Only `NN-*.md` files are assembled. `_meta.yaml` holds metadata; `outline.md`, `decisions.md`, and `build/` are ignored. A single `.md` file is also accepted for one-shot mode.

## Metadata

`_meta.yaml` fields and defaults are documented in `references/input-format.md`. The required set is:

```yaml
document_type: курсовой проект
discipline: Компьютерные системы и сети
topic: ...
student: Иванов И. И.
student_full: Иванов Иван Иванович
group: 10701124
course: 2
supervisor: Петров П. П.
supervisor_title: доц.
supervisor_label: Руководитель
faculty: ...
department: ...
university: ...
ministry: ...
city: Минск
year: 2026
```

Missing fields produce one consolidated error. `--preview` and `--allow-placeholders` use visible `[ФИО]`-style placeholders and print what remains.


## Layout rules

- A figure (image or captioned code listing) and its caption stay on the same page; a figure that fits on one empty page is never split. The builder enforces this through keep-next/keep-lines styles (`Figure`, `CodeBlockKeep`, `BlankLineKeep`, `CodeBlock`); do not fake it with manual page breaks or empty paragraphs.
- Every body page (cover, note sheet, and TOC excluded) must be at least ~75% full. `validate.py --pdf` measures the rendered pages and warns `page N is X% full (minimum 75%)`.
- Fix every fill warning by tweaking the Markdown, not the DOCX: move a figure/listing to where it fits, change `width=NN%` or crop the image, add/trim substantive text in that section, rebalance adjacent sections, move a listing longer than a page to an appendix. No filler, no invented facts, no manual page breaks.
- Repeat build → render → validate until there are no fill warnings and no figure/caption page errors.

## Markdown essentials

- `# 1 Обзор состояния вопроса` — numbered H1 (rendered `1 ОБЗОР СОСТОЯНИЯ ВОПРОСА`); `# ВВЕДЕНИЕ` — structural H1; `# ПРИЛОЖЕНИЕ А` — appendix.
- `## 1.1 ...`, `### 1.1.1 ...`.
- Blank lines in the source only separate blocks. The builder inserts the методичка's one free line around figures, tables, and listings, before H2/H3 headings, and after every heading level (H1–H3); authors do not add empty paragraphs.
- `![Caption](images/fig.png){#fig:arch width=85%}` — figure; the builder adds `Рисунок 3.1 — Caption`.
- `{{fig:arch}}`, `{{tbl:params}}`, `{{lst:scan}}`, `{{sec:design}}` — cross-references resolved to numbers. Unresolved references are errors in final builds.
- Fenced code with `caption="..." #lst:scan` — listing; it shares the figure counter and is captioned `Рисунок N.M — ...`.
- `::: table "Caption" {#tbl:params}` + pipe table + `:::` — table.
- `::: file "Program.cs"` + fenced code — appendix code file.
- `==TODO: ...==` — visible draft marker; final build fails unless `--allow-placeholders`.
- `$$...$$` — build error; formulas are out of scope.

Full syntax: `references/input-format.md`.

## Numbering rules

- Heading numbers are written by the author (free-form structure) and validated for sequence. H1 must start with a digit or be a known structural title. H2/H3 must start with hierarchical numbers.
- Figures, listings, and tables are numbered automatically from the current H1 number. Appendix figures become `Рисунок А.1`.
- Captions are generated; do not type `Рисунок 1.1 —` yourself. The builder rejects captions that already contain the word `Рисунок`/`Таблица`.
- Use `{{fig:...}}` instead of typing numbers in prose. This prevents the class of error found in the reference files.

## Styles and formatting changes

All formatting lives in `assets/template.docx`:

| Element | Style |
|---|---|
| Body | `BodyText` |
| H1 / structural H1 / H2 / H3 | `Heading1` / `Heading1Structural` / `Heading2` / `Heading3` |
| Figure / caption / table caption | `Figure` / `Caption` / `TableCaption` |
| Code / captioned code / file label | `CodeBlock` / `CodeBlockKeep` / `CodeLabel` |
| Free line / glued free line | `BlankLine` / `BlankLineKeep` |
| Bullets / ordered / bibliography | `ListParagraph` + numbering 1/2/3 |
| Table | `BNTUTable` + `TableText` / `TableHeader` |
| Header / TOC | `Header` / `TOC1–3`, `TOCHeading` |
| Title pages | `Title*` / `Note*` |
| Bold / italic / draft | `Strong` / `Emphasis` / `DraftNote` |

To change formatting:

```bash
# edit one style in the template, then rebuild
python scripts/style_edit.py assets/template.docx BodyText --size 15 --line 1.25

# or edit an existing document's style; every paragraph using it updates
python scripts/style_edit.py build/note.docx Caption --align left
```

`references/styles.md` maps every element to its style and lists what `style_edit.py` can change. If a one-off exception is genuinely needed, create a derived named style; never use direct formatting. The validator scans for direct formatting and will fail the build if it appears.

Do not edit `word/document.xml` by hand to change fonts or indents. If a style change is not supported by `style_edit.py`, edit `word/styles.xml` (or the style in Word/LibreOffice) and rebuild.

## TOC and page numbers

- The TOC is a real Word field (`TOC \o "1-3" \h \z \u`).
- The builder pre-populates its cached result with page numbers computed from a rendered PDF. On delivery the TOC is already correct; pressing F9 in Word refreshes it after edits.
- If PDF rendering is unavailable, the build completes with `00` placeholders and a warning. Run `render.py`, then rebuild.
- TOC pages have no header/page number.

## Validation and rendering

```bash
python scripts/render.py build/note.docx --outdir build/note
python scripts/validate.py build/note.docx --pdf build/note/note.pdf
```

`validate.py` checks:

- no direct formatting (fonts, sizes, indents, spacing, borders, shading);
- all named styles exist and the expected style values (mismatches are warnings so intentional style edits are allowed);
- heading/caption/TOC presence and numbering patterns;
- numbered H1 text is uppercase;
- the free-line contract: one empty `BlankLine`/`BlankLineKeep` before every H2/H3, around every figure, table, and listing, and after every heading level (H1–H3), with none before a page-breaking H1;
- unresolved placeholders and `TODO` markers;
- page margins and header `PAGE` field;
- with `--pdf`: figure/caption same-page check (image pages from `pdfimages`) and body-page fill (warning below `--min-fill`, default 75%);
- TOC page numbers against the rendered PDF.

Use `--strict` when you want style-value mismatches to fail too. `render.py` finds LibreOffice in this order: `$LIBREOFFICE_PATH`, `libreoffice`, `/opt/libreoffice26.8/program/soffice`, `soffice`.

## Quality checklist

Before delivery, run `references/checklist.md` and check:

- cover and note sheet fields are real, not placeholders;
- every figure has an image and a caption;
- every table has a caption above it and a header row;
- every listing has a caption below it;
- every figure/listing and its caption are on the same page; no short figure is split;
- no body page is under ~75% full (`validate.py --pdf` reports no fill warnings);
- one free line before each heading, around each figure/table/listing, and after every heading level (H1–H3); none before a page-breaking H1;
- numbered H1 headings are uppercase;
- code lines fit the text width (warn over 100 chars);
- TOC page numbers match the PDF;
- header name and page number are correct;
- page count is plausible for the assignment (17–40 for a full coursework);
- no `==TODO:`, `[ФИО]`, `[?ref]`, or English filler remains.

## Files

- `assets/template.docx` — styles, numbering, headers, page setup. This is the style source.
- `assets/example/` — chaptered demo; `assets/example.docx` is the assembled reference.
- `scripts/build.py` — build/assemble/preview.
- `scripts/init_project.py` — scaffold.
- `scripts/style_edit.py`, `scripts/list_styles.py` — style changes.
- `scripts/render.py`, `scripts/validate.py` — QA.
- `references/` — formatting, styles, workflow, structure, writing style, input format, checklist.

## Installation

This skill is delivered as a normal folder. To make it discoverable in future sessions:

```bash
ln -s "$PWD/bntu-poyasnitelnaya-zapiska" ~/.dsh/skills/bntu-poyasnitelnaya-zapiska
# or copy it
```

It is not in the current session's skill catalog until installed. See `README.md`.

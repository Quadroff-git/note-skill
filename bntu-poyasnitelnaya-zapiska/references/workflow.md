# Workflows: one-shot and chapter by chapter

The skill supports two modes. Choose based on the user's preference and the document length. For a full coursework (17–40 pages), chapter-by-chapter is usually better because it keeps the user in the loop and catches style/content problems early.

## Choosing a mode

| Situation | Mode |
|---|---|
| User wants the document fast, brief is complete | one-shot |
| Document is long, or the user wants to review as it grows | chapter-by-chapter |
| The assignment structure is unusual | chapter-by-chapter, outline first |
| Only a small edit to an existing note | one-shot rebuild of the affected chapter, then full assemble |

Ask once: “Хотите, чтобы я собирал записку целиком или шёл по главам и показывал каждую?” Do not ask again per chapter.

## One-shot

1. Read the assignment, code, screenshots, and any existing drafts.
2. Collect metadata in one message: document type, discipline, topic, student, group, course, supervisor + title, city/year, dates (optional).
3. Write the project:
   - either a single `note.md`, or a project directory with `_meta.yaml` and `NN-*.md`;
   - follow `references/structure.md` if the user has no outline;
   - use `{{fig:...}}`, `{{tbl:...}}`, `{{lst:...}}` instead of typed numbers.
4. Build full, render, inspect, validate, fix.
5. Deliver the DOCX and PDF preview.

## Chapter-by-chapter

### 1. Intake

Ask once for:

- document type (`курсовой проект` / `курсовая работа`);
- discipline and topic;
- student short name + full name for the header;
- group and course;
- supervisor and supervisor title;
- city/year;
- optional dates (сроки выполнения, дата защиты);
- source materials: code, screenshots, diagrams, existing text.

If a field is unknown, leave it as a placeholder and tell the user it will remain visible until supplied. Never invent it.

### 2. Outline

Propose an H1/H2 outline. For each H1 give:

- a one-line purpose;
- 2–4 H2 headings;
- expected length (pages);
- which figures/tables/code it will need.

Get approval before writing prose. Save the outline to `outline.md`.

### 3. Scaffold

```bash
python scripts/init_project.py my-note --skeleton project
# or --skeleton guidelines / --skeleton free
```

Fill `_meta.yaml`. The scaffold creates chapter stubs with `==TODO: ...==`, which are visible in previews and fail a final build.

### 4. Per-chapter loop

For each chapter:

1. **Plan.** Write 3–5 bullets: what the chapter proves, which sources/figures it uses, what it does not cover.
2. **Draft.** Write the Markdown file. Keep the heading number from the outline. Use refs, not typed numbers.
3. **Preview.** Build only this chapter:

   ```bash
   python scripts/build.py my-note --only design -o build/design.docx --preview
   python scripts/render.py build/design.docx --outdir build/design
   ```

   `--only` accepts the slug (`design`), the stem (`04-design`), or the filename. The builder still parses the whole project, so `Рисунок 3.1` and `{{fig:...}}` from other chapters keep their final numbers.
4. **Review.** Show the rendered pages. Ask 2–3 targeted questions:
   - Does the chapter answer the outline item?
   - Are the facts/terms correct?
   - Is any figure/table missing or unnecessary?
5. **Revise.** Edit the Markdown, rebuild the preview. Repeat until approved.
6. **Record decisions.** Add agreed terms/facts to `decisions.md` (not included in the document).

Do not start the next chapter until the user approves or says to continue. If the user is away, continue only if they explicitly asked for autonomous work; otherwise stop at a clear handoff.

### 5. Front matter preview

Review the cover and note sheet early, because title-page fields are easy to get wrong:

```bash
python scripts/build.py my-note --only front -o build/front.docx --preview
python scripts/render.py build/front.docx --outdir build/front
```

This produces cover + note sheet + TOC placeholder, with no body. The TOC page numbers are `00` until the full assembly.

### 6. Assembly

```bash
python scripts/build.py my-note -o build/note.docx
python scripts/render.py build/note.docx --outdir build/note
python scripts/validate.py build/note.docx --pdf build/note/note.pdf
```

The full build:

- adds cover, note sheet, TOC;
- computes TOC page numbers from a rendered PDF;
- checks numbering and unresolved refs;
- validates direct formatting and content.

`validate.py --pdf` also checks the layout of the rendered pages: every image figure caption must be on the same page as its image, and every body page is measured for fill. A page below ~75% is reported as `page N is X% full (minimum 75%)`; these warnings are blockers for delivery.

For each fill warning, edit the Markdown and rebuild/render/validate again:

- move a figure or listing to a nearby place where it fits (e.g. before the paragraph that references it, or after the next paragraph);
- change a figure's `width=NN%` or crop the source image so figure + caption fit the page;
- add or trim substantive text in the section so its last page is fuller;
- rebalance content between adjacent sections;
- move a code listing longer than one page to an appendix.

Never add filler, empty paragraphs, or manual page breaks. Repeat until there are no fill warnings and no figure/caption page errors.

Inspect the whole PDF, not only the chapters. Look for:

- a table split across pages or a caption separated from its table;
- an underfilled page (validate reports it; also check section ends and pages before a figure);
- a heading at the bottom with no following text;
- a code line that overflows the right margin;
- a TOC page number mismatch;
- a page with only one line.

### 7. Delivery

Deliver:

- the `.docx`;
- optionally the PDF preview;
- a short list of remaining placeholders, warnings, and deliberate deviations (margins, no `[x]` citations, no formulas).

## Preview semantics

| Flag | Effect |
|---|---|
| `--preview` | no TOC by default, placeholders allowed, unresolved refs become `[?ref]`, page count checks relaxed |
| `--only <slug>` | emit only the selected chapters; parse the whole project for numbering/labels |
| `--only front` | cover + note sheet + TOC only |
| `--with-front-matter` | include cover/note/TOC with a chapter preview |
| `--no-toc` | suppress TOC even in a full build |
| `--no-pdf` | do not compute TOC page numbers; they stay `00` and a warning is printed |
| `--allow-placeholders` | final build with visible placeholders and draft markers instead of failing |

Preview page numbers are local to the preview and are not the final page numbers. Say this when showing them.

## DOCX edits during review

The Markdown project is authoritative. If the user edits the DOCX directly:

1. Read the requested change from the DOCX/PDF.
2. Apply it to the relevant `NN-*.md` file.
3. Rebuild.
4. Do not keep both versions; the DOCX is regenerated.

If the user wants to keep hand edits in the final document, agree on a different workflow first; v1 does not round-trip DOCX edits.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `missing required metadata` | empty `_meta.yaml` field | fill it, or preview with `--allow-placeholders` |
| `H1 ... neither numbered nor structural` | free-form heading without a number | add `1 ` or mark `{.structural}` |
| `H1 number ... out of sequence` | skipped/duplicated section number | renumber H1/H2 |
| `unresolved reference {{fig:...}}` | missing label or label typo | add `{#fig:...}` or fix the token |
| TOC numbers are `00` | PDF rendering unavailable | run `render.py`, rebuild, or press F9 in Word |
| `draft markers remain` | `==TODO:...==` in a final build | finish the text or pass `--allow-placeholders` |
| validator reports direct formatting | someone edited the DOCX by hand | rebuild from Markdown; change the style instead |
| table splits badly | too many rows for the page | shorten the table, split it, or accept the repeated header |
| code overflows | line > ~100 chars | wrap the code in the source or reduce the font via `CodeBlock` style |
| `page N is X% full (minimum 75%)` | section end, or a figure/listing moved to the next page | move/resize the figure or listing, add/trim real text in that section, or move a >1-page listing to an appendix; rebuild, re-render, re-validate |
| `figure caption on page X but its image is on page Y` | figure styles were edited or direct formatting broke the keep chain | restore the template styles; rebuild |

## Collaboration etiquette

- Show rendered pages, not raw XML.
- State what changed since the previous preview.
- Ask 2–3 specific questions, not “is this okay?”.
- Keep terminology consistent across chapters; record choices in `decisions.md`.
- Do not over-polish one chapter while the outline is still moving.
- Surface deliberate deviations from the методичка once, in the final summary, not repeatedly.

# Pre-delivery checklist

Run this before handing the DOCX to the user. It is intentionally short; the detailed rules are in `formatting.md`, `styles.md`, and `writing-style.md`.

## Metadata and title pages

- [ ] `document_type`, `discipline`, `topic`, `student`, `student_full`, `group`, `course`, `supervisor`, `supervisor_title`, `year` are real values.
- [ ] `supervisor_label` matches the department convention (`Руководитель` / `Принял` / `Приняла`).
- [ ] Cover: ministry/university/faculty/department are correct; topic is bold italic; executor block is left-indented.
- [ ] Note sheet: 16 pt `ПОЯСНИТЕЛЬНАЯ ЗАПИСКА`; `к курсовому проекту` / `к курсовой работе` matches the document type; executor block is complete.
- [ ] `Минск <year>` is correct.
- [ ] No placeholders (`[ФИО]`, `[Тема]`, `[группа]`, `[год]`).

## TOC and page numbers

- [ ] TOC label is `СОДЕРЖАНИЕ`.
- [ ] TOC field is present; entries include all H1–H3.
- [ ] Page numbers match the PDF (`validate.py --pdf`).
- [ ] No header/page number on cover, note sheet, or TOC.
- [ ] Header on body pages: correct name left, page number right.

## Headings

- [ ] H1 numbered `1`, `2`, …; no gaps or duplicates.
- [ ] Numbered H1 text is uppercase; H2/H3 are sentence case with a hierarchical number.
- [ ] H2 `1.1`, `1.2`, …; H3 `1.1.1`, ….
- [ ] Structural headings (`ВВЕДЕНИЕ`, `ЗАКЛЮЧЕНИЕ`, `СПИСОК…`, `ПРИЛОЖЕНИЕ…`) are centered and unnumbered.
- [ ] One free line before every H2/H3 (and between H1 and H2); none before a page-breaking H1.
- [ ] One free line after every heading level (H1–H3) before the next block.
- [ ] Every H1 starts a new page.
- [ ] No heading at the bottom of a page without following text.

## Figures and listings

- [ ] Every figure has an image file and a caption below it.
- [ ] The figure/listing and its caption are on the same page; a figure/listing that fits on one page is not split.
- [ ] One free line between text and image, image and caption, caption and following text.
- [ ] Every listing has a caption below it and uses `Рисунок N.M — …`; listing free lines follow the figure rule.
- [ ] Caption numbers are sequential within the section, including listings.
- [ ] Every figure/listing is referenced in the text before it appears.
- [ ] Image width fits the text area; aspect ratio is preserved.
- [ ] Code lines fit the width (no silent overflow); warnings resolved.
- [ ] Appendix code uses `Файл <name>` and no figure caption.

## Tables

- [ ] Every table has a caption above it.
- [ ] One free line between text and caption, caption and table, table and following text.
- [ ] Header row is bold, gray, and repeated on page breaks.
- [ ] No row is split across pages.
- [ ] Table width fits the text area; no cell overflows.
- [ ] Every table is referenced in the text before it appears.

## Lists and bibliography

- [ ] Bullet items start lowercase, end with `;` (except the last, `.`).
- [ ] No manually typed bullet characters or numbers.
- [ ] Bibliography entries use `1.` numbering and 1.3 cm first-line indent.
- [ ] No `[x]` citations in v1 (documented deviation).
- [ ] Sources are real; no invented books/URLs.

## Text quality

- [ ] No `==TODO:`, `[?ref]`, `Lorem ipsum`, or English filler.
- [ ] Terminology is consistent (`программа` / `приложение` / `ПО`).
- [ ] Abbreviations are defined at first use.
- [ ] No `я`, no direct address, no rhetorical questions.
- [ ] Paragraphs are 3–6 sentences; no wall of text.
- [ ] Units use superscripts (`Н/м²`, `кг/м³`) and non-breaking spaces.
- [ ] Quotes are `«…»`; dashes are em dashes with spaces.
- [ ] No unsupported claims or empty clichés.

## Package and visual check

- [ ] `python scripts/validate.py build/note.docx --pdf build/note/note.pdf` exits 0.
- [ ] Render pages 1, 2, 3, a figure page, a table page, and an appendix; inspect them.
- [ ] No blank page at the end, except intentional front-matter-only previews.
- [ ] `assets/example.docx` still builds and validates (smoke test).
- [ ] Delivered file opens in Word/LibreOffice without a repair prompt.
- [ ] Page count is plausible (17–40 for a full coursework; the example is shorter).

## Final message

State:

- where the DOCX and PDF are;
- what is still a placeholder or warning;
- the deliberate deviations (margins, no `[x]` citations, no formulas, no ГОСТ frames);
- how to change formatting (one style, `style_edit.py`).

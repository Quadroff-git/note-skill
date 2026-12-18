# Style catalog and single-style changes

The document is built from `assets/template.docx`. Every content element references one of the named styles below; the builder does not write direct fonts, sizes, indents, spacing, borders, or shading into `word/document.xml`.

## Element → style

| Element | Style ID | Type | Key properties |
|---|---|---|---|
| Body paragraph | `BodyText` | paragraph | TNR 14, justified, first-line 680, line 276 |
| Normal/fallback | `Normal` | paragraph | same as BodyText |
| Numbered H1 | `Heading1` | paragraph | TNR 14 bold, left 680 (1.2 cm), page-break-before |
| Structural H1 | `Heading1Structural` | paragraph | Heading1 + centered |
| H2 | `Heading2` | paragraph | TNR 14 bold, first-line 680 (1.2 cm) |
| H3 | `Heading3` | paragraph | TNR 14 bold, first-line 680 (1.2 cm) |
| Figure paragraph | `Figure` | paragraph | centered, keep-next, keep-lines |
| Figure/listing caption | `Caption` | paragraph | TNR 14, centered, no indent, keep-lines |
| Table caption | `TableCaption` | paragraph | TNR 14, left, no indent, keep-next |
| Code block | `CodeBlock` | paragraph | Courier New 10, left, single, keep-lines |
| Captioned code block | `CodeBlockKeep` | paragraph | CodeBlock + keep-next |
| Code file label | `CodeLabel` | paragraph | TNR 14, left, keep-next |
| Free line | `BlankLine` | paragraph | empty, based on Normal, line 276 |
| Glued free line | `BlankLineKeep` | paragraph | `BlankLine` + keep-next |
| List item | `ListParagraph` | paragraph | numbering 1 (bullet) or 2 (ordered); first-line 680, left 0 |
| Bibliography entry | `Bibliography` | paragraph | TNR 14, first-line 737, numbering 3 |
| Table body cell | `TableText` | paragraph | TNR 14, left, single |
| Table header cell | `TableHeader` | paragraph | TNR 14 bold, centered, keep-next |
| Table grid | `BNTUTable` | table | full borders, gray first row |
| Header | `Header` | paragraph | TNR 12, center tab 4677 + right tab 9354 |
| TOC heading | `TOCHeading` | paragraph | TNR 14 bold, centered |
| TOC level 1/2/3 | `TOC1/2/3` | paragraph | 14 pt, dot leader, indents 0/280/560 |
| Cover organization | `TitleOrg` | paragraph | 12 pt, centered |
| Cover type | `TitleType` | paragraph | 16 pt bold, centered |
| Cover discipline | `TitleDiscipline` | paragraph | 14 pt, centered |
| Cover topic | `TitleTopic` | paragraph | 14 pt bold italic |
| Cover executor | `TitleExecutor` | paragraph | 14 pt, left 2880 |
| Cover dates | `TitleDate` | paragraph | 14 pt, left 2880 |
| Cover city | `TitleCity` | paragraph | 14 pt, centered |
| Note sheet organization | `NoteOrgFirst` / `NoteOrg` | paragraph | 14 pt, centered; first page-break |
| Note sheet title | `NoteTitle` | paragraph | 16 pt bold |
| Note sheet subtitle | `NoteSubtitle` | paragraph | 14 pt bold |
| Note sheet discipline | `NoteDiscipline` | paragraph | 14 pt bold |
| Note sheet topic | `NoteTopic` | paragraph | 14 pt bold |
| Note sheet executor | `NoteExecutor` | paragraph | 14 pt, left 2880 |
| Note sheet lines | `NoteExecutorLine` | paragraph | 14 pt, left 2880 |
| Note sheet city | `NoteCity` | paragraph | 14 pt, centered |
| Bold | `Strong` | character | bold |
| Italic | `Emphasis` | character | italic |
| Inline code | `CodeInline` | character | Courier New 10 |
| Hyperlink | `Hyperlink` | character | blue underline |
| Draft marker | `DraftNote` | character | yellow highlight, dark red |

Numbering definitions live in `word/numbering.xml`: 1 = bullet `–` (en dash), 2 = ordered `1)`, 3 = bibliography `1.`.

## Free lines

The методичка's “one free line” is a real empty paragraph, never paragraph spacing:

- `BlankLine` separates a block from the next heading/figure/table/listing and follows a figure/table/listing group. It has no `keepNext`, so it cannot be dragged to the top of a new page.
- `BlankLineKeep` is the same paragraph with `keepNext`. It is used only inside a group, where the blank must stay with the element below: image→caption, table caption→table, `Файл …`→code, code→listing caption.

Both are based on `Normal` with first-line 0, left alignment, 0 before/after, and line 276. The builder inserts them; authors do not type empty paragraphs. Every heading (H1–H3) is followed by one `BlankLine` before the next block (shared with the before-block rule; none before a page-breaking H1 or at the end of the body). Numbered H1 text is uppercased by the parser before it reaches the document or the TOC.

## What is allowed to be direct

These are structural, not formatting, and are the only direct XML properties in `word/document.xml`:

- Section properties (`sectPr`): page size, margins, header references, page numbering.
- Table geometry: `tblW`, `tblGrid`, `tcW`, `gridSpan`, `vMerge`, `tblLook`, `cantSplit`, `tblHeader`.
- Image size/placement (`wp:inline`, `wp:extent`).
- Field codes (`fldChar`, `instrText`, `PAGE`, `TOC`).
- Numbering references (`numPr`).
- Character style references (`rStyle`).

The validator rejects `rPr` children other than `rStyle`, and rejects `jc`, `ind`, `spacing`, `shd`, `pBdr`, `tblBorders`, `tcBorders`, `tcMar`, and similar properties in the document part. It also checks the header parts.

## Change one style

### Template (all future builds)

```bash
# inspect the catalog
python scripts/list_styles.py assets/template.docx

# change the body text to 15 pt / 1.25 and rebuild
python scripts/style_edit.py assets/template.docx BodyText --size 15 --line 1.25

# change figure captions to left-aligned
python scripts/style_edit.py assets/template.docx Caption --align left

# restore a value
python scripts/style_edit.py assets/template.docx BodyText --size 14 --line 1.15
```

`style_edit.py` writes `word/styles.xml` inside the DOCX and preserves the package. Supported flags:

`--font`, `--size`, `--bold`, `--no-bold`, `--italic`, `--no-italic`, `--align`, `--first-line` (cm), `--left-indent` (cm), `--line` (multiplier), `--space-before` (pt), `--space-after` (pt), `--color`.

It supports paragraph and character styles. Table styles are edited directly in `word/styles.xml` or via Word/LibreOffice; `references/formatting.md` lists the values.

### Existing document

```bash
python scripts/style_edit.py build/note.docx BodyText --size 15
```

Every paragraph using `BodyText` updates immediately because the document uses styles, not direct formatting. Re-render and re-validate after the change. `validate.py` reports a style-value mismatch as a warning by default, so an intentional change does not fail the build; use `--strict` only when you want to enforce the reference values.

### One-off exception

Create a derived style instead of formatting one paragraph:

1. Duplicate the base style in `word/styles.xml` (e.g., `BodyTextCompact`, based on `BodyText`).
2. Give it the needed property.
3. Add it to this catalog and to `validate.py` if it should be checked.

Never use toolbar formatting. The no-direct-formatting scan will catch it.

## Table style

`BNTUTable` is a table style with:

- full single black borders (top, left, bottom, right, insideH, insideV);
- cell margins top/bottom 55, left/right 108;
- `firstRow` conditional formatting: bold + fill `D9D9D9`;
- centered table.

To change the header fill or borders, edit the `BNTUTable` style in `word/styles.xml` (or use Word's table style editor). The table XML only references `w:tblStyle w:val="BNTUTable"` and column widths; it contains no borders or shading.

## Style check values

`validate.py` warns when the resolved style values differ from `references/formatting.md`:

- `Normal` / `BodyText`: TNR, 14 pt, justified, first-line 680, line 276.
- `Heading1/2/3`: TNR, 14 pt, bold, 0 before/after; numbered H1 text uppercase.
- `Caption`: centered, no first-line indent, 0 before/after.
- `TableCaption`, `Figure`, `CodeLabel`: 0 before/after.
- `BlankLine` / `BlankLineKeep`: 0 before/after, no first-line indent; `BlankLineKeep` has `keepNext`.
- `ListParagraph`: first-line 680, left 0; list definitions 1/2: level 0 `left=0`, `firstLine=680`, `suff=space`.
- `CodeBlock`: Courier New 10 pt, keep-lines; `CodeBlockKeep`: keep-next. `Figure`: keep-next + keep-lines; `Caption`: keep-lines; `BlankLineKeep`: keep-next.
- `Header`: TNR 12 pt.
- Margins: 30/15/20 mm; header/footer distance 720 twips in both sections.
- Body free-line contract: one empty `BlankLine`/`BlankLineKeep` at each required gap, no blank before a page-breaking H1.

Warnings are informational so style changes are allowed. `--strict` turns them into failures.

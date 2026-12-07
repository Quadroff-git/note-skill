# Formatting specification

This is the exact formatting contract for the skill. The builder implements it through named styles in `assets/template.docx`; `validate.py` checks it. Values are in twips (1440 per inch, 567 per cm) and points.

## Page setup

| Item | Value |
|---|---|
| Paper | A4, 11906 × 16838 twips |
| Left margin | 1985 twips = 35 mm |
| Right margin | 851 twips = 15 mm |
| Top/bottom, body | 1418 twips = 25 mm |
| Top, cover/note/TOC section | 2022 twips = 35.6 mm |
| Header distance | 709 twips in body; 0 in front-matter section |
| Footer | 0; no footer |
| Language | ru-RU |
| Hyphenation | automatic, on |
| Fonts | Times New Roman for text; Courier New for code |

The front-matter section (cover + note sheet + TOC) has no header. The body section starts on a new page and has the running header. Page numbers count from the cover, so the first body page carries its real number.

## Body text

Style: `BodyText`, based on `Normal`.

| Property | Value |
|---|---|
| Font | Times New Roman 14 pt (sz 28) |
| Alignment | justified |
| First-line indent | 680 twips = 1.2 cm |
| Left/right indent | 0 |
| Line spacing | 276/240 = 1.15 |
| Space before/after | 0 |
| Widow/orphan control | on |
| Language | ru-RU |

`Normal` carries the same values so unstyled body-like content remains consistent. The builder never sets direct paragraph or run formatting.

## Headings

All headings: Times New Roman 14 pt bold, keep-with-next. H1 has page-break-before.

| Style | Use | Indent | Alignment | Space before | Outline level |
|---|---|---|---|---|---|
| `Heading1` | numbered H1 (`1 Обзор…`) | left 680 = 1.2 cm, first-line 0 | left | 320 | 0 |
| `Heading1Structural` | `ВВЕДЕНИЕ`, `ЗАКЛЮЧЕНИЕ`, `СПИСОК…`, `ПРИЛОЖЕНИЕ…` | 0 | center | inherited 320 | 0 |
| `Heading2` | `1.1 …` | left 0, first-line 680 = 1.2 cm | left | 320 | 1 |
| `Heading3` | `1.1.1 …` | left 0, first-line 680 = 1.2 cm | left | 320 | 2 |

The 320-twip space before is the “one free line” required by the методичка. It is paragraph spacing, not an empty paragraph. H1 starts a new page; `NoteOrgFirst` and `TOCHeading` also start a new page.

Numbered headings are sentence case, with a space after the number (`1 Обзор`, `1.1 Описание`). The author writes the number; the builder does not renumber. Structural headings are centered and unnumbered.

## Figures and captions

- Figure paragraph: style `Figure`, centered, no indent, keep-with-next, space before 320, after 120.
- Images are inline and centered; scaled to at most 16 cm wide and 20 cm high, aspect ratio preserved.
- Caption: style `Caption`, Times New Roman 14 pt, centered, no indent, space before 120, after 320.
- Format: `Рисунок N.M — Caption` (em dash, space on both sides, no period).
- Numbering: within the current H1. Appendix figures use `Рисунок А.1`.
- Captions go below the image.
- Every figure must be referenced in the text before it appears: `… приведена на рисунке {{fig:label}}.`

Code listings use the same figure counter and the same `Caption` style (the chosen v1 convention). A listing is captioned `Рисунок N.M — …` and the caption goes below the code block.

## Tables

- Caption: style `TableCaption`, 14 pt, left, no indent, keep-with-next, space before 320, after 120.
- Format: `Таблица N.M — Caption` (em dash, no period).
- Caption above the table.
- Table style: `BNTUTable`; full single grid, 0.5 pt black borders, cell margins 55/108 twips.
- Header row: `TableHeader` style, bold, centered, light-gray fill `D9D9D9`, repeated on the next page.
- Body cells: `TableText`, 14 pt, left, single spacing.
- Rows cannot split across pages (`cantSplit`).
- Table width 9070 twips, equal columns; the last column absorbs the remainder.
- Tables are centered via the table style.

## Lists

- Bullet: numbering definition 1, marker `-`, marker at 1.25 cm, text at 1.9 cm (left 1069, hanging 360).
- Ordered: definition 2, `1)`, same indents.
- Bibliography: definition 3, `1.`, no hanging, first-line 737 twips = 1.3 cm.
- List paragraphs use `ListParagraph` (bibliography uses `Bibliography`).
- Items are separate paragraphs. The author writes `;` after all but the last item, and `.` after the last.
- Do not type bullet characters or numbers manually.

## Code

- Style `CodeBlock`: Courier New 10 pt, left, no indent, single spacing, zero before/after.
- The first line of a body listing uses `CodeBlockFirst` (space before 240); subsequent lines use `CodeBlock`.
- Appendix file code uses `CodeLabel` (14 pt, “Файл …”) and `CodeBlock` for every line.
- Tabs are expanded to four spaces; spaces are preserved; lines are separate paragraphs.
- No syntax highlighting, line numbers, shading, or frames.
- Lines longer than 100 characters produce a warning; the builder does not shrink or wrap them silently.
- Body listing caption below the block; appendix code has no figure caption, only the `Файл …` label.

## Header

- Style `Header`, Times New Roman 12 pt (sz 24).
- Left: `student_full, гр. group` (or `student` if no full name).
- Right: `PAGE` field.
- Present only in the body section; absent from cover, note sheet, and TOC.
- If no name is supplied, only the page number is shown.

## TOC

- Heading: `СОДЕРЖАНИЕ`, style `TOCHeading`, 14 pt bold, centered, page-break-before, space after 240.
- Entries: styles `TOC1`, `TOC2`, `TOC3`, 14 pt, left, single spacing.
- H2 indent 280 twips (0.5 cm), H3 560 twips (1.0 cm).
- Right tab at 9070 twips with dot leader.
- The TOC is a real Word field `TOC \o "1-3" \h \z \u`; its cached result is filled with page numbers computed from the rendered PDF.
- No header/page number on TOC pages.

## Title page: cover

Styles: `TitleOrg`, `TitleType`, `TitleDiscipline`, `TitleTopic`, `TitleExecutor`, `TitleDate`, `TitleCity`.

| Line | Style | Size / alignment |
|---|---|---|
| Ministry, university, faculty, department | `TitleOrg` | 12 pt, centered |
| `КУРСОВОЙ ПРОЕКТ` (or `КУРСОВАЯ РАБОТА`) | `TitleType` | 16 pt bold, centered, space before 1800 |
| `по дисциплине: «…»` | `TitleDiscipline` | 14 pt, centered |
| `на тему: «…»` | `TitleTopic` | 14 pt bold italic, centered |
| `Выполнил: ст. гр. … …` | `TitleExecutor` | 14 pt, left indent 2880 |
| `Руководитель: …` | `TitleDate` | 14 pt, same indent |
| Optional dates | `TitleDate` | 14 pt |
| `Минск 2026` | `TitleCity` | 14 pt, centered, space before 2400 |

Hyphenation is suppressed on title-page styles.

## Title page: explanatory-note sheet

Styles: `NoteOrgFirst`, `NoteOrg`, `NoteTitle`, `NoteSubtitle`, `NoteDiscipline`, `NoteTopic`, `NoteExecutor`, `NoteExecutorLine`, `NoteCity`.

| Line | Style | Size / alignment |
|---|---|---|
| University, department | `NoteOrgFirst` / `NoteOrg` | 14 pt, centered; first line page-break-before |
| `ПОЯСНИТЕЛЬНАЯ ЗАПИСКА` | `NoteTitle` | 16 pt bold, centered, space before 1200 |
| `к курсовому проекту` | `NoteSubtitle` | 14 pt bold, centered |
| `по дисциплине «…»` | `NoteDiscipline` | 14 pt bold, centered |
| `Тема: «…»` | `NoteTopic` | 14 pt bold, centered |
| `Исполнитель: …` | `NoteExecutor` | 14 pt, left indent 2880 |
| `Студент … курса … группы` | `NoteExecutorLine` | 14 pt |
| `Руководитель: …` | `NoteExecutorLine` | 14 pt |
| `Минск 2026` | `NoteCity` | 14 pt, centered, space before 2400 |

The default variant omits the ministry and faculty on the note sheet and uses a plain executor block, matching the методичка's Appendix 2 and the РПВС example. The cover keeps the ministry, university, faculty, and department.

## Bibliography

Style `Bibliography`, numbering definition 3.

- 14 pt, Times New Roman, left-aligned.
- First-line indent 737 twips = 1.3 cm; no hanging indent; wrapped lines return to the left margin (matches both examples).
- Automatic `1.` numbering, dot after the number.
- No `[x]` citations in v1 (user decision). The методичка requires them; this is a documented deviation.
- Entries follow the examples' ГОСТ-like order: author, title, edition, place, publisher, year, pages.

## Appendices

- H1 is `ПРИЛОЖЕНИЕ А`, `ПРИЛОЖЕНИЕ Б`, centered via `Heading1Structural`.
- Appendix subsections use `## А.1 …`.
- No ГОСТ “основная надпись” frames.
- Code appendices use `::: file "Name.cs"`, which emits `Файл Name.cs` (`CodeLabel`) and `CodeBlock` lines.
- Figures in appendices use `Рисунок А.1`.

## Decision log

| Decision | Value | Source |
|---|---|---|
| Formatting baseline | examples' actual formatting | Q&A |
| Body | TNR 14, 1.15, indent 1.2 cm, justified | examples |
| Margins | 35/15/25 mm | examples |
| Heading sizes | 14 pt for H1/H2/H3 | examples |
| Heading case/numbering | sentence case, `1 Обзор`, `1.1 Описание` | examples |
| Structure | free-form headings, no fixed skeleton | Q&A |
| Title pages | two pages, guideline/РПВС defaults | Q&A |
| Assignment sheet | excluded | Q&A |
| TOC | `СОДЕРЖАНИЕ`, real Word field, cached correct numbers | Q&A |
| Header | name left + page right, 12 pt | Q&A |
| Typography | `«…»`, em dash, ru-RU, decimal comma, superscript units | Q&A |
| Hyphenation | on | Q&A |
| Listings | `Рисунок N.M`, shared figure counter | Q&A |
| Code font | Courier New 10 pt | Q&A |
| Appendices | lettered А/Б, no frames | Q&A |
| Bibliography | 1.3 cm indent, `1.` numbering, no `[x]` | Q&A |
| Tables | 14 pt, full grid, bold gray header | Q&A |
| Formulas | unsupported | Q&A |
| Example | neutral chaptered demo | Q&A |

## Known deviations from the методичка

These are intentional for v1 and must be surfaced if the user asks for strict compliance:

- Margins are 35/15/25 mm instead of 30/10/20 mm.
- Body line spacing is 1.15 instead of 1.25.
- First-line indent is 1.2 cm instead of the методичка's ambiguous “1.5”.
- H2 is 14 pt instead of 13 pt.
- Numbered H1 is sentence case with a space, not uppercase with a dot.
- No `[x]` citations.
- Appendices are lettered and have no ГОСТ frames.
- Listings share the figure counter (`Рисунок`, not `Листинг`).

`references/styles.md` explains how to change any of these as a single style edit.

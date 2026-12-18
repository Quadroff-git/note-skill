# Input format

The builder accepts either a project directory or a single Markdown file.

## Project directory

```
my-note/
├── _meta.yaml
├── outline.md              # planning only; ignored
├── decisions.md            # planning only; ignored
├── 01-intro.md
├── 02-review.md
├── 03-requirements.md
├── 04-design.md
├── 05-implementation.md
├── 06-user-guide.md
├── 07-conclusion.md
├── 08-bibliography.md
├── 09-appendix-a.md
├── 10-appendix-b.md
├── images/
└── build/                  # ignored
```

Only files matching `NN-*.md` are included, sorted by filename. `_meta.yaml`, `outline.md`, `decisions.md`, `images/`, and `build/` are ignored.

Chapter slugs for `--only`:

- `--only design` matches `04-design.md`;
- `--only 04-design` matches the same file;
- `--only 04-design.md` matches the same file;
- `--only front` builds cover + note sheet + TOC only.

## `_meta.yaml`

```yaml
document_type: курсовой проект      # or курсовая работа
discipline: Компьютерные системы и сети
topic: Сетевая утилита поиска дубликатов
student: Иванов И. И.
student_full: Иванов Иван Иванович
group: 10701124
course: 2
supervisor: Петров П. П.
supervisor_title: доц.
supervisor_label: Руководитель      # or Принял / Приняла
faculty: Факультет информационных технологий и робототехники (ФИТР)
department: Кафедра программного обеспечения информационных систем и технологий
university: Белорусский национальный технический университет
ministry: Министерство образования Республики Беларусь
city: Минск
year: 2026
dates: []                            # optional lines, e.g. "Сроки выполнения: ..."
header_name: ""                     # empty = student_full + group
toc_title: СОДЕРЖАНИЕ
listings: figure                    # only 'figure' in v1
code_font_size: 10                  # informational; the CodeBlock style owns the value
hyphenation: true
layout:
  margins: [30, 15, 20]             # mm; informational in v1
```

Required for a full build: `topic`, `discipline`, `student`, `group`, `supervisor`, `year`. Missing fields produce one error listing all of them. `--preview` and `--allow-placeholders` fill them with visible placeholders and print the list.

`document_type` controls `КУРСОВОЙ ПРОЕКТ` vs `КУРСОВАЯ РАБОТА` on the cover and `к курсовому проекту` vs `к курсовой работе` on the note sheet.

`student_full` is used in the header. If absent, `student` is used.

`supervisor_label` controls `Руководитель:` / `Принял:` / `Приняла:` on the cover. The note sheet always says `Руководитель`.

`dates` is a list of strings; each becomes a `TitleDate` line on the cover.

`header_name` overrides the full header text; if empty, the builder uses `student_full` (or `student`) plus `, гр. <group>`.

## Single-file mode

```
note.md
_meta.yaml   # optional, next to the file
```

If `_meta.yaml` is absent, the builder uses an empty metadata dict. A full build then fails the required-field check; use `--allow-placeholders` or provide the YAML.

## Markdown syntax

### Headings

```
# ВВЕДЕНИЕ
# 1 Обзор состояния вопроса
## 1.1 Предметная область
### 1.1.1 ...
# ПРИЛОЖЕНИЕ А
## А.1 Схема
```

- H1 starting with a digit is a numbered section. The builder renders numbered H1s in capitals (`# 3 Проектирование приложения` → `3 ПРОЕКТИРОВАНИЕ ПРИЛОЖЕНИЯ`); write them in normal case.
- An unnumbered H1 from the structural set (`ВВЕДЕНИЕ`, `ЗАКЛЮЧЕНИЕ`, `СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ`, `СОДЕРЖАНИЕ`, `ОГЛАВЛЕНИЕ`, `АННОТАЦИЯ`, `РЕФЕРАТ`, `ПРИЛОЖЕНИЕ …`) or any other all-caps H1 without a number is centered and unnumbered. Structural titles are uppercased by the builder (`# Введение` renders as `ВВЕДЕНИЕ`).
- Any other H1 is a build error asking for a number or a structural title.
- H2/H3 should start with a hierarchical number. Missing numbers trigger a warning; H1 sequence gaps/duplicates are errors.
- A label can be attached for `{{sec:...}}`: `# 3 Проектирование {#sec:design}`. Without a label, the slug of the title is used.

### Paragraphs

Separate paragraphs with a blank line. Consecutive plain lines are joined into one paragraph with spaces. Source blank lines are separators only: the builder generates the методичка's free lines as empty paragraphs around figures, tables, and listings, before H2/H3 headings, and after every heading level, so do not try to control spacing by adding empty lines.

Inline:

- `**bold**` → `Strong` character style.
- `*italic*` → `Emphasis` character style.
- `` `code` `` → `CodeInline` character style.
- `==TODO: text==` → `DraftNote` (yellow highlight, dark red).
- `{{fig:label}}`, `{{tbl:label}}`, `{{lst:label}}`, `{{sec:label}}` → resolved numbers.

Do not use HTML. Do not use Markdown tables outside `::: table`.

### Figures

```
![Архитектура приложения](images/architecture.png){#fig:architecture width=85%}
```

- Caption is required.
- `#fig:label` is optional; if absent, a slug of the caption is used.
- `width` is optional: `85%` or `12cm` is not supported in v1; only percentages are parsed. The image is also capped to 16 cm × 20 cm.
- The builder emits the image, then `Рисунок N.M — Caption`.
- Do not type `Рисунок N.M —` in the caption; it is rejected.

### Listings

````
```csharp caption="Метод обработки заявки" #lst:process
public async Task ProcessAsync(...)
{
    ...
}
```
````

- Caption is required for a body listing; it is emitted below the code as `Рисунок N.M — Caption` (shared figure counter).
- `#lst:label` is optional; auto slug from the caption.
- A listing is emitted as one paragraph with line breaks: captioned body listings use `CodeBlockKeep` (kept with the caption, and kept together when they fit on one page), appendix and uncaptioned code use `CodeBlock`.
- Tabs are expanded to 4 spaces.
- Code without a caption and without `::: file` is emitted unnumbered with a warning.

### Tables

```
::: table "Поля сущности «Заявка»" {#tbl:fields}
| Поле | Тип | Назначение |
|---|---|---|
| id | целое | номер заявки |
| subject | строка | тема |
:::
```

- First row is the header.
- Caption is above the table; the builder emits `Таблица N.M — Caption`.
- Pipe separators; no merged cells in v1.
- A separator row of dashes is ignored.
- Do not type `Таблица N.M —` in the caption; it is rejected.

### Appendix code

```
# ПРИЛОЖЕНИЕ Б

::: file "ClaimService.cs"
```csharp
...
```
```

`::: file` applies to the next fenced code block and emits `Файл ClaimService.cs` followed by the code. No figure caption is added.

### Cross-references

- `{{fig:architecture}}` → `3.1`
- `{{tbl:fields}}` → `3.1`
- `{{lst:process}}` → `4.1`
- `{{sec:design}}` → `3`

Write the surrounding words yourself: `приведена на рисунке {{fig:architecture}}`, `указаны в таблице {{tbl:fields}}`.

Unresolved references are errors in a final build; in `--preview` they render as `[?fig:label]`.

### Draft markers

`==TODO: уточнить схему==` renders as `DraftNote`. A final build fails if any remain unless `--allow-placeholders` is passed. Use them during chapter-by-chapter work.

### Unsupported

- `$$...$$` formulas: build error.
- Markdown images without a caption: build error.
- HTML, footnotes, comments, and raw XML: not supported.
- Nested lists, merged table cells, landscape pages: not supported in v1.

## Numbering rules

- H1 numbers are preserved and validated: `1`, `2`, … in order. Duplicate/gap → error.
- H2/H3 numbers are preserved; a mismatch with the parent produces a warning.
- Figure/listing/table counters reset at each H1.
- In an appendix, the key is the letter: `Рисунок А.1`, `Таблица А.1`.
- In a structural section without a number, figures use a global counter (`Рисунок 1`); prefer putting figures in numbered sections.

## Build commands

```bash
# full document
python scripts/build.py my-note -o build/note.docx

# one chapter, no TOC, provisional numbers
python scripts/build.py my-note --only design -o build/design.docx --preview

# front matter only
python scripts/build.py my-note --only front -o build/front.docx --preview

# no TOC page computation
python scripts/build.py my-note -o build/note.docx --no-pdf

# allow visible placeholders/draft markers in a full build
python scripts/build.py my-note -o build/note.docx --allow-placeholders
```

## Error messages

| Message | Meaning |
|---|---|
| `missing required metadata` | fill `_meta.yaml` or use `--allow-placeholders` |
| `H1 ... neither numbered nor structural` | add a number or use a structural title |
| `H1 number ... out of sequence` | renumber H1 |
| `unresolved reference` | add a label or fix the token |
| `image not found` | fix the path relative to the project root |
| `caption ... must not contain the word 'Рисунок'` | remove the typed number |
| `table has no rows` | fix the `::: table` block |
| `unclosed code fence` / `unclosed ::: table block` | add the closing fence/directive |
| `draft markers remain` | finish text or use `--allow-placeholders` |

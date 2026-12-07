# Writing style

The target is formal Russian academic prose used in БНТУ course work: impersonal, specific, and explanatory. It is closer to an engineering report than to a blog post or a marketing text.

## Voice and person

- Write in the third person or impersonally. Do not use `я`.
- Avoid `мы` unless the genre requires it. Prefer:
  - `была разработана`, `реализовано`, `предусмотрено`;
  - `программа позволяет`, `модуль содержит`, `сервер принимает`;
  - `следует отметить`, `необходимо учитывать`, `рекомендуется`.
- Do not address the reader as `вы`. In the user guide, write about `пользователь`.
- Do not use `автор считает`, `на мой взгляд`, `очевидно`, `как известно` without a source.

## Paragraphs

- One idea per paragraph.
- 3–6 sentences is a good target. A paragraph of one sentence is usually a transition that belongs in the previous or next paragraph.
- Start with a topic sentence that names the subject.
- Then explain, give a consequence, or compare.
- End with a transition to the next idea, not with a rhetorical question.
- Avoid a chain of 40+ word sentences. Split them.

## Sentence patterns

Useful, natural constructions:

- Definition: `X представляет собой Y`, `под X понимается Y`, `X называется Y`.
- Composition: `X включает Y`, `X состоит из Y`, `в состав X входят Y`.
- Purpose: `X предназначен для Y`, `X позволяет Y`, `X обеспечивает Y`.
- Cause: `это обусловлено`, `приводит к`, `связано с`, `в результате`.
- Contrast: `однако`, `при этом`, `в отличие от`, `несмотря на`.
- Sequence: `сначала`, `затем`, `после этого`, `на завершающем этапе`.
- Summary: `таким образом`, `в результате`, `итогом стало`.

Avoid:

- `является` in every sentence; use `представляет собой`, `служит`, `выступает`.
- `данный` in every sentence; use `этот`, `указанный`, `рассматриваемый`.
- `очень`, `значительно`, `существенно` without a number or comparison.
- `играет важную роль`, `неотъемлемая часть`, `в современном мире` as empty openers.
- `было принято решение` when `реализовано` is enough.

## Section-level style

### Introduction

- Start from a concrete problem, not from the century.
- State the object and subject.
- State the goal in one sentence.
- List 4–6 tasks that map to the sections.
- End with practical significance or the structure of the work.

### Review

- Define the domain terms.
- Describe 3–5 analogues/approaches with concrete criteria: platform, functions, limits.
- End with the gap: what is missing and why the chosen solution addresses it.
- Do not write a product catalogue; each analogue must support a decision.

### Requirements

- Use parallel constructions: `ПО должно …`, `интерфейс должен …`.
- Separate functional and non-functional requirements.
- State constraints explicitly: platform, language, data format, network.
- Do not include requirements the implementation will not meet.

### Design

- Explain the architecture before the diagram, then interpret the diagram.
- Name each layer/module and its responsibility.
- For the data model, give a field table and describe relationships.
- For protocols, show a request/response example.
- For UI, describe the scenario, not every pixel.

### Implementation

- Describe the module/class and its responsibility.
- Show a key fragment, not the whole file.
- Explain non-obvious logic and error handling.
- Connect the fragment to the design decision.

### User guide

- Start from launch.
- Describe the main screen and controls.
- Walk through the main scenario step by step.
- Describe errors and recovery.
- Use screenshots with captions.

### Conclusion

- Restate the goal and what was done.
- List concrete results.
- State practical value.
- Suggest further development.
- Do not add new facts.

## Phrase bank

Use sparingly and vary the wording.

**Problem/actuality**
- `Актуальность темы обусловлена …`
- `Практическая задача состоит в …`
- `При отсутствии … возникает …`
- `Это приводит к …`

**Goal/tasks**
- `Целью работы является …`
- `Для достижения цели необходимо решить следующие задачи: …`
- `В рамках работы требуется …`

**Composition**
- `Приложение включает …`
- `В состав модуля входят …`
- `Структурно программа состоит из …`

**Function**
- `Модуль предназначен для …`
- `Класс отвечает за …`
- `Сервер принимает … и возвращает …`
- `Интерфейс позволяет …`

**Design rationale**
- `Выбор обусловлен …`
- `Такое решение позволяет …`
- `Разделение … обеспечивает …`
- `В отличие от …, предложенный подход …`

**Implementation**
- `Реализация выполнена …`
- `Для … используется …`
- `Обработка ошибок организована …`
- `Данные сохраняются …`

**Testing**
- `Для проверки … был проведён …`
- `В качестве исходных данных использованы …`
- `Результаты приведены …`
- `Испытания подтвердили …`

**Conclusion**
- `В ходе выполнения работы …`
- `Разработанный модуль позволяет …`
- `Итогом стала …`
- `Дальнейшее развитие может быть связано с …`

## Terminology

Choose one term per document and keep it:

| Concept | Preferred | Avoid mixing with |
|---|---|---|
| Software | `программное обеспечение`, `ПО` (define once) | `софт`, `продукт` |
| Application | `приложение` | `программа` in the same paragraph |
| Tool | `утилита` (only for a small utility) | `приложение` |
| Module | `модуль` | `компонент` unless it is a component |
| Interface | `интерфейс` | `UI`, `GUI` without definition |
| User | `пользователь` | `клиент` unless network client |

Define abbreviations at first use: `автоматизированное рабочее место (АРМ)`. Do not introduce an abbreviation used once.

## Numbers, units, dates

- Decimal comma: `1,25`, `0,02 м`.
- Thousands separated by a non-breaking space: `10 000`.
- Units with a non-breaking space: `15 м`, `20 с`, `5 Н`.
- Superscript powers: `Н/м²`, `кг/м³`, `10⁹`.
- Ranges with an en dash: `2024–2026`, `17–40`.
- Dates: `01.05.2026`.
- At sentence start, spell out a number or rewrite the sentence.

## Quotes and dashes

- Use `«…»` for quotes, including UI labels: `кнопка «Подключиться»`.
- Nested quotes: `«… „…“ …»` is acceptable but rare; avoid nesting.
- Em dash with spaces for a pause or explanation: `сервер — программа, которая …`.
- En dash without spaces for ranges.
- Hyphen for compound words.

## Code and UI names

- Code identifiers in plain text: `BeamData`, `ProcessAsync`, `MainWindow`. Do not use backticks in the final document.
- Preserve case.
- UI labels in quotes: `пункт «Файл»`, `кнопка «Создать»`.
- File names in plain text or quotes: `Program.cs`.
- Do not translate class names.

## Anti-patterns

| Bad | Better |
|---|---|
| `В современном мире информационные технологии играют важную роль.` | `Рост объёма обращений требует автоматизации их учёта.` |
| `Данное приложение является очень удобным и мощным.` | `Приложение позволяет отфильтровать заявки по статусу и подразделению.` |
| `Было принято решение реализовать …` | `Реализован модуль …` |
| `Очевидно, что …` | `Это следует из …` / remove |
| `Функционал` | `функциональность` |
| `Юзер` | `пользователь` |
| `В рамках данного проекта было сделано много всего.` | `Разработаны серверная часть, клиентское приложение и модуль отчётов.` |

## Paragraph example

Weak:

> В современном мире очень важна автоматизация. Данное приложение является удобным. Оно позволяет работать с заявками. Функционал включает много возможностей.

Better:

> Рост числа обращений делает ручной учёт заявок трудоёмким: записи дублируются, а статус обращения приходится уточнять у исполнителя. Разработанный модуль хранит заявки в едином реестре, позволяет назначать исполнителя и фиксирует каждое изменение статуса. За счёт этого сокращается время обработки обращения и повышается достоверность отчётности.

## Checklist for a chapter

- The chapter answers the outline item.
- The first paragraph states the chapter's purpose.
- Every figure/table/listing is referenced and explained.
- No unsupported claim.
- Terminology is consistent with previous chapters.
- No `==TODO:`, no placeholders, no English filler.
- Paragraphs are 3–6 sentences and are not a wall of text.

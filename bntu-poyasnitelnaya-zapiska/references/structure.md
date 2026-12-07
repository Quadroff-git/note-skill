# Structure guidance

The skill does not enforce a fixed section list. The author supplies headings; the builder formats and validates numbering. This file provides two approved skeletons and section recipes. Use one only if the assignment does not prescribe its own structure.

## General rules

- Start with `ВВЕДЕНИЕ`, end the main part with `ЗАКЛЮЧЕНИЕ`, then `СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ`, then appendices.
- H1 numbered sections use `1 `, `2 `, …; H2 use `1.1 `, `1.2 `; H3 use `1.1.1 `.
- Structural headings (`ВВЕДЕНИЕ`, `ЗАКЛЮЧЕНИЕ`, `СПИСОК…`, `ПРИЛОЖЕНИЕ…`) are centered and unnumbered.
- Numbered H1 text is rendered in capitals by the builder; write the Markdown in normal case (`# 1 Техническое задание` → `1 ТЕХНИЧЕСКОЕ ЗАДАНИЕ`).
- Each H1 starts a new page.
- A section should have a lead paragraph before any list, figure, or table.
- Every figure/table/listing is referenced before it appears.
- A typical full coursework is 17–40 pages including appendices. The example is intentionally shorter.

## Skeleton A: project profile (КСИС/РПВС style)

Use when the assignment is a software project with review, requirements, design, implementation, and a user guide.

```
ВВЕДЕНИЕ
1 Обзор состояния вопроса
  1.1 Описание и анализ предметной области
  1.2 Обзор аналогов
  1.3 Описание использованных технологий
2 Требования к программному обеспечению
  2.1 Функциональные требования
  2.2 Нефункциональные требования
3 Проектирование приложения
  3.1 Описание вариантов использования
  3.2 Архитектура приложения
  3.3 Модель данных
  3.4 Проектирование интерфейса
4 Реализация
  4.1 Серверная часть
  4.2 Клиентская часть
5 Руководство пользователя
6 Методика испытаний (если требуется)
ЗАКЛЮЧЕНИЕ
СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ
ПРИЛОЖЕНИЕ А
ПРИЛОЖЕНИЕ Б
```

Approximate lengths: introduction 1.5–3 pages; review 3–6; requirements 2–3; design 4–8; implementation 4–8; user guide 3–6; testing 2–4; conclusion 1–2.

## Skeleton B: guidelines profile (ОАиП style)

Use when the assignment follows the методичка's structure.

```
ВВЕДЕНИЕ
1 Техническое задание
  1.1 Постановка задачи
  1.2 Исходные данные
2 Проектирование структуры программы
  2.1 Разработка модульной структуры программы
  2.2 Выбор способа организации данных
  2.3 Разработка перечня пользовательских функций
3 Разработка алгоритмов работы программы
  3.1 Алгоритм функции main
  3.2 Алгоритм функции …
4 Описание работы программы
ЗАКЛЮЧЕНИЕ
СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ
ПРИЛОЖЕНИЕ
```

This profile is only a heading skeleton. The formatting defaults in this skill still follow the examples (see `formatting.md`), not the методичка's 30/10/20 margins and 1.25 spacing.

## Section recipes

### ВВЕДЕНИЕ

1. Actuality: why the problem matters, with a concrete consequence.
2. Object and subject of the work.
3. Goal in one sentence.
4. Tasks as a short list or a paragraph.
5. Practical significance.
6. Optional: structure of the work.

Avoid a history of the industry and generic “in the modern world” filler.

### Обзор состояния вопроса

- Describe the domain, terms, and constraints.
- Review 3–5 analogues or approaches; compare by concrete criteria.
- Conclude with the gap the work fills.
- Do not turn the review into a product catalogue; every analogue must support a design decision.

### Требования

- Functional requirements as parallel bullets: “ПО должно …”.
- Non-functional requirements grouped by reliability, interface, performance, security.
- State constraints (platform, language, data format).
- Do not list requirements the implementation will not meet.

### Проектирование

- Use cases or scenarios.
- Architecture with a diagram and a short explanation of each layer/module.
- Data model with a table of fields and a description of relationships.
- Protocol/API if the system is distributed.
- UI prototype if the assignment requires it.
- Tooling choices with reasons, not just names.

### Реализация

- Describe modules/classes and their responsibilities.
- Show only key code fragments in the body; full code goes to the appendix.
- Explain non-obvious algorithms and error handling.
- Link each fragment to the design decision it implements.

### Руководство пользователя

- Start from launch and connection.
- Describe the main screen and controls.
- Walk through the primary scenario step by step.
- Describe error messages and recovery.
- Include screenshots with captions.

### Методика испытаний

- State the test goal and environment.
- Give input data and expected/actual results.
- Cover normal, boundary, and error cases.
- Conclude with a short assessment.

### ЗАКЛЮЧЕНИЕ

- Restate the goal and what was actually done.
- List concrete results (modules, algorithms, tests).
- State practical value.
- Suggest further development.
- Do not introduce new facts or citations.

### Список литературы

- 5–15 sources, alphabetical or by citation order.
- Books, manuals, standards, electronic resources.
- No `[x]` citations in v1; this is a deliberate deviation.

### Приложения

- Full code, large diagrams, tables, test protocols.
- Lettered А, Б, …; each appendix starts on a new page.
- Code files are introduced with `Файл Name.cs`.
- Figures use `Рисунок А.1`.

## Adapting the structure

If the assignment gives a different list, use it verbatim. Keep:

- `ВВЕДЕНИЕ` first;
- `ЗАКЛЮЧЕНИЕ` after the main part;
- bibliography after the conclusion;
- appendices last;
- no “СОДЕРЖАНИЕ” heading in the Markdown (the builder generates it).

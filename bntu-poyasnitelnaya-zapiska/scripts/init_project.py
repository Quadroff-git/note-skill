#!/usr/bin/env python3
"""Scaffold a note project with metadata, outline, and chapter stubs."""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml

META = {
    "document_type": "курсовой проект",
    "discipline": "[Дисциплина]",
    "topic": "[Тема]",
    "student": "[ФИО]",
    "student_full": "[ФИО полностью]",
    "group": "[группа]",
    "course": "[курс]",
    "supervisor": "[Руководитель]",
    "supervisor_title": "",
    "supervisor_label": "Руководитель",
    "faculty": "Факультет информационных технологий и робототехники (ФИТР)",
    "department": "Кафедра программного обеспечения информационных систем и технологий",
    "university": "Белорусский национальный технический университет",
    "ministry": "Министерство образования Республики Беларусь",
    "city": "Минск",
    "year": "[год]",
    "dates": [],
    "toc_title": "СОДЕРЖАНИЕ",
}

SKELETONS = {
    "project": [
        ("01-intro", "ВВЕДЕНИЕ"),
        ("02-review", "1 Обзор состояния вопроса"),
        ("03-requirements", "2 Требования к программному обеспечению"),
        ("04-design", "3 Проектирование приложения"),
        ("05-implementation", "4 Реализация"),
        ("06-user-guide", "5 Руководство пользователя"),
        ("07-conclusion", "ЗАКЛЮЧЕНИЕ"),
        ("08-bibliography", "СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ"),
    ],
    "guidelines": [
        ("01-intro", "ВВЕДЕНИЕ"),
        ("02-task", "1 Техническое задание"),
        ("03-design", "2 Проектирование структуры программы"),
        ("04-algorithms", "3 Разработка алгоритмов работы программы"),
        ("05-description", "4 Описание работы программы"),
        ("06-conclusion", "ЗАКЛЮЧЕНИЕ"),
        ("07-bibliography", "СПИСОК ИСПОЛЬЗОВАННОЙ ЛИТЕРАТУРЫ"),
        ("08-appendix", "ПРИЛОЖЕНИЕ А"),
    ],
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a note project.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--skeleton", choices=["free", "project", "guidelines"], default="free")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    d = args.directory
    if d.exists() and any(d.iterdir()) and not args.force:
        print(f"error: {d} is not empty; use --force to overwrite", file=__import__("sys").stderr)
        return 2
    d.mkdir(parents=True, exist_ok=True)
    (d / "images").mkdir(exist_ok=True)
    (d / "_meta.yaml").write_text(
        yaml.safe_dump(META, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    outline = ["# План работы", ""]
    if args.skeleton == "free":
        (d / "01-chapter.md").write_text("# 1 Раздел\n\n==TODO: текст раздела==\n", encoding="utf-8")
        outline.append("# 1 Раздел")
    else:
        for slug, title in SKELETONS[args.skeleton]:
            (d / f"{slug}.md").write_text(f"# {title}\n\n==TODO: текст раздела==\n", encoding="utf-8")
            outline.append(f"# {title}")
    (d / "outline.md").write_text("\n".join(outline) + "\n", encoding="utf-8")
    print(f"created {d} ({args.skeleton})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

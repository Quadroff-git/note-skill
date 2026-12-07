"""Locate heading pages in a rendered PDF for the TOC cached result."""
from __future__ import annotations

import re
from pathlib import Path

from render import pdf_text_pages


def _norm(text: str) -> str:
    return re.sub(r"\s+", "", text).replace("\u00ad", "")


def find_toc_end(pages: list[str]) -> int:
    """Return the 0-based index of the last TOC page, or -1 if none."""
    last = -1
    for idx, text in enumerate(pages):
        if text.count(".....") >= 3:
            last = idx
    return last


def heading_pages(pdf: Path, headings: list[str]) -> dict[str, int]:
    pages = pdf_text_pages(pdf)
    toc_end = find_toc_end(pages)
    norm_pages = [_norm(p) for p in pages]
    out: dict[str, int] = {}
    for heading in headings:
        needle = _norm(heading)
        found = None
        for idx in range(toc_end + 1, len(norm_pages)):
            if needle and needle in norm_pages[idx]:
                found = idx + 1
                break
        if found is None:
            # fall back to the last occurrence anywhere
            for idx in range(len(norm_pages) - 1, -1, -1):
                if needle and needle in norm_pages[idx]:
                    found = idx + 1
                    break
        if found is not None:
            out[heading] = found
    return out

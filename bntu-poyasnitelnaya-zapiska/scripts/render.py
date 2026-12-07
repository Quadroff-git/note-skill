#!/usr/bin/env python3
"""Render a DOCX to PDF and PNG using LibreOffice and Poppler."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class RenderError(RuntimeError):
    pass


def find_soffice() -> str:
    env = os.environ.get("LIBREOFFICE_PATH")
    candidates = [
        env,
        shutil.which("libreoffice"),
        "/opt/libreoffice26.8/program/soffice",
        shutil.which("soffice"),
        "/usr/bin/soffice",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise RenderError("LibreOffice not found. Set LIBREOFFICE_PATH or install libreoffice.")


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 180):
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout)
    if result.returncode != 0:
        raise RenderError(f"command failed ({result.returncode}): {' '.join(cmd)}\n{result.stdout}\n{result.stderr}")
    return result


def convert_to_pdf(docx: Path, outdir: Path) -> Path:
    outdir.mkdir(parents=True, exist_ok=True)
    soffice = find_soffice()
    with tempfile.TemporaryDirectory(prefix="bntu-lo-") as tmp:
        env = dict(os.environ)
        env["HOME"] = tmp
        env["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
        env["XDG_CACHE_HOME"] = str(Path(tmp) / ".cache")
        profile = Path(tmp) / "profile"
        profile.mkdir()
        cmd = [
            soffice,
            f"-env:UserInstallation=file://{profile}",
            "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(docx),
        ]
        subprocess.run(cmd, env=env, text=True, capture_output=True, timeout=180)
    pdf = outdir / (docx.stem + ".pdf")
    if not pdf.exists():
        raise RenderError(f"LibreOffice did not produce {pdf}")
    return pdf


def pdf_page_count(pdf: Path) -> int:
    result = _run(["pdfinfo", str(pdf)])
    for line in result.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split(":", 1)[1].strip())
    raise RenderError(f"cannot read page count from {pdf}")


def pdf_text_pages(pdf: Path) -> list[str]:
    count = pdf_page_count(pdf)
    pages = []
    for page in range(1, count + 1):
        result = _run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"])
        pages.append(result.stdout)
    return pages


def pdf_to_png(pdf: Path, outdir: Path, dpi: int = 110) -> list[Path]:
    outdir.mkdir(parents=True, exist_ok=True)
    prefix = outdir / "page"
    _run(["pdftoppm", "-png", "-r", str(dpi), str(pdf), str(prefix)])
    return sorted(outdir.glob("page-*.png"))


def render(docx: Path, outdir: Path, dpi: int = 110) -> dict:
    pdf = convert_to_pdf(docx, outdir)
    pages = pdf_to_png(pdf, outdir / "pages", dpi=dpi)
    return {
        "pdf": pdf,
        "page_count": pdf_page_count(pdf),
        "png": pages,
    }


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Render a DOCX to PDF/PNG.")
    parser.add_argument("docx", type=Path)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--dpi", type=int, default=110)
    args = parser.parse_args()
    info = render(args.docx, args.outdir, args.dpi)
    print(f"pdf: {info['pdf']} ({info['page_count']} pages)")
    for p in info["png"]:
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

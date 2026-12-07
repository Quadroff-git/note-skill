#!/usr/bin/env python3
"""List styles in a DOCX with their key direct properties."""
from __future__ import annotations

import argparse
from pathlib import Path

from lxml import etree

from ooxml import NS, qn, read_package

W = NS["w"]


def val(node, path):
    el = node
    for part in path.split("/"):
        if el is None:
            return ""
        el = el.find(qn("w:" + part))
    return el.get(qn("w:val"), "") if el is not None else ""


def main() -> int:
    parser = argparse.ArgumentParser(description="List DOCX styles.")
    parser.add_argument("docx", type=Path)
    args = parser.parse_args()
    parts, _ = read_package(args.docx)
    root = etree.fromstring(parts["word/styles.xml"])
    print(f"{'type':10} {'id':28} {'name':28} font/size  align/indent")
    for st in root.findall(qn("w:style")):
        stype = st.get(qn("w:type"), "")
        sid = st.get(qn("w:styleId"), "")
        name = val(st, "name") if st.find(qn("w:name")) is not None else ""
        font = val(st, "rPr/rFonts") or st.find(qn("w:rPr"))
        fnode = st.find(qn("w:rPr") + "/" + qn("w:rFonts")) if st.find(qn("w:rPr")) is not None else None
        font = fnode.get(qn("w:ascii"), "") if fnode is not None else ""
        sz = val(st, "rPr/sz")
        jc = val(st, "pPr/jc")
        ind = st.find(qn("w:pPr") + "/" + qn("w:ind")) if st.find(qn("w:pPr")) is not None else None
        ind_s = ""
        if ind is not None:
            ind_s = " ".join(f"{k.split('}')[-1]}={v}" for k, v in ind.attrib.items())
        print(f"{stype:10} {sid:28} {name:28} {font}/{sz:4} {jc:6} {ind_s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

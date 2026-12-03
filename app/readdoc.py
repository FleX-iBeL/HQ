#!/usr/bin/env python3
"""Read a Word file or a PDF as plain text (3 December 2026). Nothing is written.

A call could read a text file, but a .docx needed another tool and a yes for every file. This prints what the
document says, so an agent can read it like any other file in the folder.

    python3 app/readdoc.py FILE [FILE ...]

A .docx is read with Python's own zip and XML (headers, footers, the body and its tables). A PDF is read with pypdf
when this computer has it, else with pdftotext when that's installed, else on a Mac with the Mac's own PDF reader; with
none of those it says so (exit 3), and the agent's own Read tool opens a PDF. Each file's text is cut at 60,000 characters, said at the cut.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

MOST = 60_000
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _para(p) -> str:
    out = []
    for el in p.iter():
        if el.tag == W + "t":
            out.append(el.text or "")
        elif el.tag == W + "tab":
            out.append("\t")
        elif el.tag in (W + "br", W + "cr"):
            out.append("\n")
    return "".join(out)


def _part(z: zipfile.ZipFile, name: str) -> list[str]:
    root = ET.fromstring(z.read(name))
    lines = []
    for el in root.iter():
        if el.tag == W + "p":
            lines.append(_para(el))
    return lines


def docx(path: str) -> str:
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        parts = sorted(n for n in names if n.startswith("word/header") and n.endswith(".xml"))
        parts += ["word/document.xml"] if "word/document.xml" in names else []
        parts += sorted(n for n in names if n.startswith("word/footer") and n.endswith(".xml"))
        lines: list[str] = []
        for n in parts:
            lines += _part(z, n)
    text = "\n".join(lines)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.strip()


def pdf(path: str) -> str | None:
    try:
        from pypdf import PdfReader  # not one of HQ's own needs: used when it's there
        return "\n\n".join((pg.extract_text() or "").strip() for pg in PdfReader(path).pages).strip()
    except ImportError:
        pass
    tool = shutil.which("pdftotext")
    if tool:
        r = subprocess.run([tool, "-layout", path, "-"], capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            return r.stdout.strip()
    if sys.platform == "darwin" and shutil.which("osascript"):  # a Mac reads a PDF itself (PDFKit); nothing to install
        js = ('ObjC.import("PDFKit"); function run(argv) { var d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0])); '
              'return d.isNil() ? "" : ObjC.unwrap(d.string) || ""; }')
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", js, os.path.abspath(path)], capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            return r.stdout.strip()
    return None


def read(path: str) -> tuple[int, str]:
    if not os.path.isfile(path):
        return 2, f"{os.path.basename(path)} isn't there."
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in (".docx", ".docm", ".dotx"):
            text = docx(path)
        elif ext == ".pdf":
            text = pdf(path)
            if text is None:
                return 3, f"{os.path.basename(path)}: this computer has nothing to read a PDF's text with; open it with the Read tool."
        else:
            return 2, f"{os.path.basename(path)}: only Word files (.docx) and PDFs; read other files as usual."
    except (zipfile.BadZipFile, KeyError, ET.ParseError):
        return 2, f"{os.path.basename(path)} doesn't open as a Word file."
    except Exception as e:  # a broken PDF and the like: say it, never a stack of lines
        return 2, f"{os.path.basename(path)} couldn't be read: {e!r}"
    if not text:
        return 0, "(no text in it: it may be a scan or only pictures)"
    if len(text) > MOST:
        text = text[:MOST] + f"\n… (cut here: {len(text) - MOST} more characters)"
    return 0, text


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    worst = 0
    for i, path in enumerate(argv):
        code, text = read(path)
        if len(argv) > 1:
            print(("\n" if i else "") + f"=== {os.path.basename(path)}")
        print(text)
        worst = max(worst, code)
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

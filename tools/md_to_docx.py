#!/usr/bin/env python3
"""Minimal Markdown -> Word converter for the project record (headings, paragraphs, bullets, numbered lists,
tables, **bold**, `code`). Usage: python tools/md_to_docx.py CAPSTONE_PROJECT_RECORD.md CAPSTONE_PROJECT_RECORD.docx"""
import re
import sys

from docx import Document
from docx.shared import Pt

INLINE = re.compile(r'(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))')


def runs(par, text):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith('**'):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith('`'):
            r = par.add_run(part[1:-1]); r.font.name = 'Consolas'; r.font.size = Pt(9)
        elif part.startswith('['):
            par.add_run(re.match(r'\[([^\]]+)\]', part).group(1))
        else:
            par.add_run(part)


def convert(src, dst):
    doc = Document(); lines = open(src, encoding='utf-8').read().splitlines(); i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```'):
            i += 1; block = []
            while i < len(lines) and not lines[i].startswith('```'):
                block.append(lines[i]); i += 1
            p = doc.add_paragraph(); r = p.add_run('\n'.join(block)); r.font.name = 'Consolas'; r.font.size = Pt(8)
        elif line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            t = doc.add_table(rows=len(rows), cols=max(len(r) for r in rows)); t.style = 'Table Grid'
            for a, r in enumerate(rows):
                for b, c in enumerate(r):
                    cell = t.cell(a, b); cell.text = ''
                    runs(cell.paragraphs[0], c)
                    if a == 0:
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
        elif m := re.match(r'^(#{1,4}) (.*)', line):
            doc.add_heading(m.group(2), level=len(m.group(1)) - 1 if len(m.group(1)) > 1 else 0)
        elif m := re.match(r'^(\s*)[*-] (.*)', line):
            runs(doc.add_paragraph(style='List Bullet' if not m.group(1) else 'List Bullet 2'), m.group(2))
        elif m := re.match(r'^\s*\d+\. (.*)', line):
            runs(doc.add_paragraph(style='List Number'), m.group(1))
        elif line.strip() and line.strip() != '---':
            runs(doc.add_paragraph(), line)
        i += 1
    doc.save(dst)


if __name__ == '__main__':
    convert(sys.argv[1], sys.argv[2])

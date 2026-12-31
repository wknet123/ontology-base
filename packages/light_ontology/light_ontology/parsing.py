"""Parse uploaded documents into text blocks with heading path / page."""
import io
import re
from dataclasses import dataclass


@dataclass
class Block:
    text: str
    heading_path: str = ''
    page: int = 0


def _md(text: str) -> list[Block]:
    blocks: list[Block] = []
    heading: list[str] = []
    buf: list[str] = []
    def flush():
        t = '\n'.join(buf).strip()
        if t:
            blocks.append(Block(t, ' / '.join(heading), 0))
        buf.clear()
    for line in text.splitlines():
        m = re.match(r'^(#{1,6})\s+(.*)', line)
        if m:
            flush()
            level = len(m.group(1))
            heading = heading[:level - 1] + [m.group(2).strip()]
        else:
            buf.append(line)
    flush()
    return blocks


def _txt(text: str) -> list[Block]:
    return [Block(p.strip(), '', 0) for p in re.split(r'\n\s*\n', text) if p.strip()]


def _pdf(content: bytes) -> list[Block]:
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(content))
    blocks: list[Block] = []
    for i, page in enumerate(reader.pages):
        txt = page.extract_text() or ''
        paras = [p.strip() for p in re.split(r'\n\s*\n', txt) if p.strip()]
        if not paras and txt.strip():
            paras = [txt.strip()]
        for p in paras:
            blocks.append(Block(p, '', i + 1))
    return blocks


def _docx(content: bytes) -> list[Block]:
    from docx import Document
    doc = Document(io.BytesIO(content))
    blocks: list[Block] = []
    heading: list[str] = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            continue
        style = p.style.name if p.style else ''
        if style.startswith('Heading'):
            try:
                level = int(style.split()[-1])
            except ValueError:
                level = 1
            heading = heading[:level - 1] + [t]
        else:
            blocks.append(Block(t, ' / '.join(heading), 0))
    return blocks


def parse_file(filename: str, content: bytes) -> list[Block]:
    ext = filename.lower().rsplit('.', 1)[-1] if '.' in filename else ''
    if ext in ('md', 'markdown'):
        return _md(content.decode('utf-8', 'ignore'))
    if ext in ('txt', 'text'):
        return _txt(content.decode('utf-8', 'ignore'))
    if ext == 'pdf':
        return _pdf(content)
    if ext == 'docx':
        return _docx(content)
    return _txt(content.decode('utf-8', 'ignore'))

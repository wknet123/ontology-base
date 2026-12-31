"""Group blocks into size-bounded chunks with overlap, preserving heading path / page."""
from dataclasses import dataclass
from .parsing import Block


@dataclass
class ChunkDraft:
    seq: int
    text: str
    heading_path: str
    page: int


def chunk_blocks(blocks: list[Block], max_chars: int = 1200, overlap: int = 150) -> list[ChunkDraft]:
    drafts: list[ChunkDraft] = []
    buf = ''
    hp, page = '', 0
    for b in blocks:
        if not buf:
            hp, page = b.heading_path, b.page
        if buf and len(buf) + len(b.text) + 1 > max_chars:
            drafts.append(ChunkDraft(len(drafts), buf.strip(), hp, page))
            buf = buf[-overlap:] + '\n' + b.text
            hp, page = b.heading_path, b.page
        else:
            buf = (buf + '\n' + b.text) if buf else b.text
    if buf.strip():
        drafts.append(ChunkDraft(len(drafts), buf.strip(), hp, page))
    return drafts

"""Split normalized documents at structural boundaries under the model token budget."""

import re

from markdown_it import MarkdownIt

MD = MarkdownIt("commonmark").enable("table")


def clean(text):
    text = re.sub(r"!?\[([^\]]*)\]\([^()\n]*(?:\([^()]*\)[^()\n]*)*\)", r"\1", text)
    text = re.sub(r"(?im)^\s*\[[^\]\n]+\]:\s*https?://.*$", "", text)
    text = re.sub(r"(?i)(?:https?:[ \t]*//[ \t]*|www\.)\S*", "", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    return text.replace("\x00", "").replace("\u00ad", "").strip()


def split_large(text, size, limit):
    if size(text) <= limit:
        yield text
        return
    mid = len(text) // 2
    start, end = mid // 2, mid + mid // 2 + 1
    for sep in ("\n\n", "\n", ". ", " "):
        cut = text.rfind(sep, start, end)
        if cut >= 0:
            mid = cut + len(sep)
            break
    if not 0 < mid < len(text):
        raise ValueError("Token limit too small for this input")
    for half in (text[:mid], text[mid:]):
        if half.strip():
            yield from split_large(half.strip(), size, limit)


def blocks(text):
    """Use parser line spans, including code fences and tables, without rendering HTML."""
    lines = text.splitlines()
    for t in MD.parse(text):
        if t.level or not t.map:
            continue
        body = "\n".join(lines[t.map[0] : t.map[1]]).strip()
        if body:
            yield int(t.tag[1]) if t.type == "heading_open" else 0, body


def _sections(pages, size, limit, *, code=False):
    for page, text in enumerate(pages, 1):
        text = clean(text)
        path = {}
        paragraph = ""
        heading = ""
        headings_only = True
        for level, body in [(0, text)] if code else blocks(text):
            if level:
                # GOTCHA: a chapter title immediately followed by a subheading
                # otherwise outranks its own explanation as a one-line match.
                if paragraph and not headings_only:
                    yield page, heading, paragraph
                    paragraph = ""
                headings_only = True
                path = {k: v for k, v in path.items() if k < level}
                path[level] = body.splitlines()[0].strip("#* ")[:128]
                heading = " › ".join(path.values())
            else:
                headings_only = False
            for ix, item in enumerate(split_large(body, size, limit)):
                merged = paragraph + "\n\n" + item if paragraph else item
                if paragraph and (ix or size(merged) > limit):
                    yield page, heading, paragraph
                    paragraph = item
                else:
                    paragraph = merged
        if paragraph:
            yield page, heading, paragraph


def chunks(pages, size, limit, *, code=False):
    """Keep adjacent short sibling instructions together within a page."""
    pending = None
    previous_parent = None
    for page, heading, body in _sections(pages, size, limit, code=code):
        parent, sep, _ = heading.rpartition(" › ")
        if pending:
            old_page, old_heading, old_text = pending
            combined = old_text + "\n\n" + body
            if (
                sep
                and page == old_page
                and parent == previous_parent
                and old_heading != heading
                and size(combined) <= min(128, limit)
            ):
                pending = (page, parent, combined)
                continue
            yield pending
        pending = (page, heading, body)
        previous_parent = parent if sep else None
    if pending:
        yield pending

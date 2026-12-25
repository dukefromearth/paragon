"""Turn already downloaded article HTML into Markdown for the offline importer."""

import re

_ERROR_TITLE = re.compile(
    r"^(?:[45]\d\d\b|just a moment|access denied|forbidden|page not found|"
    r"sign in\b|log ?in\b|error \d+|attention required|robot check|captcha|"
    r"security check|are you (?:a )?human)",
    re.I,
)
_WALL = re.compile(
    r"verify (?:that )?you are (?:a )?human|checking your browser|"
    r"enable javascript and cookies to continue|access to this page requires authorization|"
    r"(?:sign in|log ?in|subscribe) to (?:continue|read (?:this|the full) article)",
    re.I,
)
_HIDDEN = re.compile(r"(?:display\s*:\s*none|visibility\s*:\s*hidden)", re.I)


def _article(tree):
    # GOTCHA: public docs can include hidden authorization notices, while
    # interactive rulebooks and code samples hide real text in folded panels.
    for node in tree.xpath(
        "//nav|//footer|//aside|//form|//dialog|//template|//noscript|"
        "//*[@role='navigation' or @role='dialog' or contains(@id,'subscription') "
        "or (contains(@class,'callout') and .//form) "
        "or contains(@id,'interactive-card-') or starts-with(@id,'did-you-find-') "
        "or contains(concat(' ',normalize-space(@class),' '),' modal ')]|"
        "//ul[li and not(li[not(a) or normalize-space(.) != normalize-space(a)])]"
    ):
        node.drop_tree()
    for node in tree.xpath("//*[@hidden or @aria-hidden='true' or @style]"):
        if (
            node.get("role") == "tabpanel"
            or "accordion" in node.get("class", "")
            or node.xpath("ancestor::main and preceding-sibling::*[1][self::button]")
        ):
            for attribute in ("style", "aria-hidden", "hidden"):
                node.attrib.pop(attribute, None)
            continue
        if (
            "hidden" in node.attrib
            or node.get("aria-hidden") == "true"
            or _HIDDEN.search(node.get("style", ""))
        ):
            node.drop_tree()
    mains = tree.xpath("//main|//*[@role='main']")
    if not mains:
        mains = tree.xpath("//article")
    if len(mains) == 1:
        # Trafilatura expects a document root. Passing a detached main element
        # can flatten headings and fenced code when its fallback runs.
        root = tree.makeelement("html")
        root.append(mains[0])
        return root
    return tree


def markdown(body: bytes) -> str:
    """Extract visible source text, headings, tables and code, or reject a non-article."""
    try:
        import trafilatura
    except ImportError as exc:
        raise ValueError("HTML extraction requires requirements-web.txt") from exc

    body = body.removeprefix(b"\xef\xbb\xbf")
    if not body.lstrip().startswith(b"<") or b"\0" in body:
        raise ValueError("Invalid HTML input")
    # GOTCHA: load_html expects a document. Standalone article fragments
    # can otherwise be rejected or flattened into plain text by the fallback.
    if not re.search(rb"<html\b", body, re.I):
        body = b"<html>" + body + b"</html>"
    tree = trafilatura.load_html(body)
    if tree is None:
        raise ValueError("Invalid HTML document")
    title = tree.xpath("normalize-space(//title)")
    if _ERROR_TITLE.match(title):
        raise ValueError(f"Site returned {title[:100]}")
    text = trafilatura.extract(
        _article(tree),
        output_format="markdown",
        include_comments=False,
        include_links=False,
        include_tables=True,
    )
    if not text or not text.strip():
        raise ValueError("No article text in HTML response")
    if _WALL.search(" ".join(text[:800].split())):
        raise ValueError("Site returned a sign-in or browser challenge")
    return text.strip()

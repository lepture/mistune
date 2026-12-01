"""ANSI terminal renderer for mistune.

Renders Markdown as coloured terminal text instead of HTML, so a CLI can show
formatted Markdown without a browser or a pager that understands HTML.

Usage::

    import mistune
    markdown = mistune.create_markdown(renderer=mistune.ANSIRenderer())
    print(markdown("# Hello **world**"))
"""
import re
from typing import Any, Dict, Iterable

from ..core import BaseRenderer, BlockState
from ..util import strip_end
from ._list import render_list, render_list_item

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
ITALIC = "\x1b[3m"
UNDERLINE = "\x1b[4m"
REVERSE = "\x1b[7m"
STRIKE = "\x1b[9m"
RED = "\x1b[31m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
CYAN = "\x1b[36m"

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _visible_len(text: str) -> int:
    """Length of a string ignoring ANSI escape sequences."""
    return len(_ANSI_RE.sub("", text))


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _visible_len(text))


class ANSIRenderer(BaseRenderer):
    """Render Markdown as ANSI-coloured plain text."""

    NAME = "ansi"

    def __init__(self, color: bool = True) -> None:
        super().__init__()
        self.color = color

    # ---------------------------------------------------------------- helpers

    def _style(self, code: str, text: str) -> str:
        if not self.color or not text:
            return text
        return f"{code}{text}{RESET}"

    def render_children(self, token: Dict[str, Any], state: BlockState) -> str:
        return self.render_tokens(token["children"], state)

    def __call__(self, tokens: Iterable[Dict[str, Any]], state: BlockState) -> str:
        # Block renderers all end with a blank line; the terminal writer adds
        # the final newline itself, so trim the tail to avoid double spacing.
        return strip_end(self.render_tokens(tokens, state)).rstrip("\n")

    # ---------------------------------------------------------------- inline

    def text(self, token: Dict[str, Any], state: BlockState) -> str:
        return str(token["raw"])

    def emphasis(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(ITALIC, self.render_children(token, state))

    def strong(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(BOLD, self.render_children(token, state))

    def strikethrough(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(STRIKE, self.render_children(token, state))

    def mark(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(REVERSE, self.render_children(token, state))

    def insert(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(UNDERLINE, self.render_children(token, state))

    def link(self, token: Dict[str, Any], state: BlockState) -> str:
        text = self.render_children(token, state)
        url = token.get("attrs", {}).get("url") or ""
        if url and url != text:
            return f"{self._style(UNDERLINE, text)} {self._style(DIM, '(' + url + ')')}"
        return self._style(UNDERLINE, text)

    def image(self, token: Dict[str, Any], state: BlockState) -> str:
        alt = self.render_children(token, state)
        url = token.get("attrs", {}).get("url") or ""
        return f"{self._style(MAGENTA, '[image]')} {alt} {self._style(DIM, url)}"

    def codespan(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(CYAN, str(token["raw"]))

    def linebreak(self, token: Dict[str, Any], state: BlockState) -> str:
        return "\n"

    def softbreak(self, token: Dict[str, Any], state: BlockState) -> str:
        return "\n"

    def blank_line(self, token: Dict[str, Any], state: BlockState) -> str:
        # Block renderers already emit their own trailing blank line; a second
        # separator here would double every paragraph gap in the terminal.
        return ""

    def inline_html(self, token: Dict[str, Any], state: BlockState) -> str:
        return str(token["raw"])

    # ---------------------------------------------------------------- blocks

    def paragraph(self, token: Dict[str, Any], state: BlockState) -> str:
        return self.render_children(token, state) + "\n\n"

    def heading(self, token: Dict[str, Any], state: BlockState) -> str:
        level = int(token["attrs"].get("level", 1))
        text = self.render_children(token, state)
        colors = {1: BOLD + BLUE, 2: BOLD + CYAN, 3: BOLD + GREEN, 4: BOLD + YELLOW}
        style = colors.get(level, BOLD)
        return self._style(style, "#" * level + " " + text) + "\n\n"

    def thematic_break(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(DIM, "\u2500" * 40) + "\n\n"

    def block_text(self, token: Dict[str, Any], state: BlockState) -> str:
        return self.render_children(token, state)

    def block_code(self, token: Dict[str, Any], state: BlockState) -> str:
        info = token.get("attrs", {}).get("info") or ""
        raw = str(token["raw"]).rstrip("\n")
        lines = []
        if info:
            lines.append(self._style(DIM, f"[{info}]"))
        lines.extend("    " + self._style(DIM, line) for line in raw.split("\n"))
        return "\n".join(lines) + "\n\n"

    def block_quote(self, token: Dict[str, Any], state: BlockState) -> str:
        body = self.render_children(token, state).rstrip("\n")
        prefix = self._style(DIM, "\u2502 ")
        return "\n".join(prefix + line for line in body.split("\n")) + "\n\n"

    def block_html(self, token: Dict[str, Any], state: BlockState) -> str:
        return str(token["raw"]) + "\n\n"

    def block_error(self, token: Dict[str, Any], state: BlockState) -> str:
        return self._style(RED, str(token["raw"])) + "\n\n"

    # ---------------------------------------------------------------- lists

    def list(self, token: Dict[str, Any], state: BlockState) -> str:
        return render_list(self, token, state)

    def list_item(self, token: Dict[str, Any], state: BlockState) -> str:
        return render_list_item(self, token, state)

    def task_list_item(self, token: Dict[str, Any], state: BlockState) -> str:
        checked = bool(token.get("attrs", {}).get("checked"))
        marker = self._style(GREEN, "[x] ") if checked else "[ ] "
        return render_list_item(self, token, state, marker)

    # ---------------------------------------------------------------- tables

    def _cell(self, cell: Dict[str, Any], state: BlockState) -> str:
        return self.render_children(cell, state).replace("\n", " ")

    def table(self, token: Dict[str, Any], state: BlockState) -> str:
        header = []
        rows = []
        for child in token["children"]:
            if child["type"] == "table_head":
                header = [self._cell(cell, state) for cell in child["children"]]
            elif child["type"] == "table_body":
                for row in child["children"]:
                    rows.append([self._cell(cell, state) for cell in row["children"]])

        columns = max([len(header)] + [len(r) for r in rows] or [0])
        if columns == 0:
            return ""

        widths = [0] * columns
        for row in ([header] if header else []) + rows:
            for index, cell in enumerate(row):
                widths[index] = max(widths[index], _visible_len(cell))

        lines = []
        if header:
            lines.append(self._style(BOLD, " | ".join(
                _pad(cell, widths[i]) for i, cell in enumerate(header)
            )))
            lines.append(self._style(DIM, "-+-".join("-" * w for w in widths)))
        for row in rows:
            lines.append(" | ".join(_pad(cell, widths[i]) for i, cell in enumerate(row)))
        return "\n".join(lines) + "\n\n"

    def table_head(self, token: Dict[str, Any], state: BlockState) -> str:  # pragma: no cover
        return self.render_children(token, state)

    def table_body(self, token: Dict[str, Any], state: BlockState) -> str:  # pragma: no cover
        return self.render_children(token, state)

    def table_row(self, token: Dict[str, Any], state: BlockState) -> str:  # pragma: no cover
        return self.render_children(token, state)

    def table_cell(self, token: Dict[str, Any], state: BlockState) -> str:  # pragma: no cover
        return self.render_children(token, state)

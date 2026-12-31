import re
from itertools import groupby
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Match

from ..helpers import PREVENT_BACKSLASH
from ..util import escape

if TYPE_CHECKING:
    from ..block_parser import BlockParser
    from ..core import BaseRenderer, BlockState, InlineState
    from ..markdown import Markdown

__all__ = ["abbr"]
Token = Dict[str, Any]

# https://michelf.ca/projects/php-markdown/extra/#abbr
REF_ABBR = (
    r"^ {0,3}\*\[(?P<abbr_key>[^\]]+)" + PREVENT_BACKSLASH + r"\]:"
    r"(?P<abbr_text>(?:[ \t]*\n(?: {3,}|\t)[^\n]+)|(?:[^\n]*))$"
)


def parse_ref_abbr(block: "BlockParser", m: Match[str], state: "BlockState") -> int:
    ref = state.env.get("ref_abbrs")
    if not ref:
        ref = {}
    key = m.group("abbr_key")
    text = m.group("abbr_text")
    ref[key] = text.strip()
    state.env["ref_abbrs"] = ref
    # abbr definition can split paragraph
    state.append_token({"type": "blank_line"})
    return m.end() + 1


def _expand_text_run(tokens: List[Token], pattern: re.Pattern[str], ref: Dict[str, str]) -> Iterator[Token]:
    # Scan the complete run once. Walk the original tokens alongside the
    # matches so unmatched slices keep their escape and emphasis flags.
    text = "".join(token["raw"] for token in tokens)
    matches = pattern.finditer(text)
    match = next(matches, None)
    offset = 0
    pos = 0
    for token in tokens:
        end = offset + len(token["raw"])
        while match and match.start() < end:
            if pos < match.start():
                yield {**token, "raw": text[pos : match.start()]}
            label = match.group()
            yield {"type": "abbr", "children": [{"type": "text", "raw": label}], "attrs": {"title": ref[label]}}
            pos = match.end()
            match = next(matches, None)
        if pos < end:
            yield token if pos == offset else {**token, "raw": text[pos:end]}
            pos = end
        offset = end


def _expand_abbreviations(state: "InlineState", tokens: List[Token], remaining: int) -> None:
    ref = state.env.get("ref_abbrs")
    if not ref or remaining <= 0:
        return

    pattern = state.env.get("abbrs_re")
    if pattern is None:
        pattern = re.compile("|".join(re.escape(k) for k in sorted(ref, key=len, reverse=True)))
        state.env["abbrs_re"] = pattern

    # An inline trigger such as "_" can split a label into several tokens.
    # Match after resolving links and before processing emphasis.
    result: List[Token] = []
    for is_text, run in groupby(tokens, key=lambda token: token["type"] == "text"):
        if is_text:
            result.extend(_expand_text_run(list(run), pattern, ref))
        else:
            result.extend(run)
    tokens[:] = result


def render_abbr(renderer: "BaseRenderer", text: str, title: str) -> str:
    if not title:
        return "<abbr>" + text + "</abbr>"
    return '<abbr title="' + escape(title) + '">' + text + "</abbr>"


def abbr(md: "Markdown") -> None:
    """A mistune plugin to support abbreviations, spec defined at
    https://michelf.ca/projects/php-markdown/extra/#abbr

    Here is an example:

    .. code-block:: text

        The HTML specification
        is maintained by the W3C.

        *[HTML]: Hyper Text Markup Language
        *[W3C]:  World Wide Web Consortium

    It will be converted into HTML:

    .. code-block:: html

        The <abbr title="Hyper Text Markup Language">HTML</abbr> specification
        is maintained by the <abbr title="World Wide Web Consortium">W3C</abbr>.

    :param md: Markdown instance
    """
    md.block.register("ref_abbr", REF_ABBR, parse_ref_abbr, before="paragraph")
    md.inline.before_finalize_hooks.append(_expand_abbreviations)
    if md.renderer and md.renderer.NAME == "html":
        md.renderer.register("abbr", render_abbr)

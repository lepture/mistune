from typing import TYPE_CHECKING, Match

from ..util import escape_url

if TYPE_CHECKING:
    from ..core import InlineState
    from ..inline_parser import InlineParser
    from ..markdown import Markdown

__all__ = ["url"]

URL_LINK_PATTERN = r"""https?:\/\/[^\s<]+[^<.,:;"')\]\s]"""

# Trailing characters the pattern already refuses as a final character.
# A ')' is trimmed only when it is unmatched, per GFM extended autolinks.
_TRAILING_PUNCT = frozenset('.,:;"\']')


def _close_url_link(text: str, src: str, start: int, pos: int, in_brackets: bool) -> tuple[str, int]:
    if in_brackets:
        close = text.find("]")
        if close >= 0:
            text = text[:close]
            pos = start + close

    def stop(ch: str) -> bool:
        if ch == "<" or ch.isspace():
            return True
        return in_brackets and ch == "]"

    while pos < len(src) and not stop(src[pos]):
        text += src[pos]
        pos += 1

    while text:
        last = text[-1]
        if last in _TRAILING_PUNCT:
            text = text[:-1]
        elif last == ")":
            if text.count(")") > text.count("("):
                text = text[:-1]
            else:
                break
        else:
            break
    return text, start + len(text)


def parse_url_link(inline: "InlineParser", m: Match[str], state: "InlineState") -> int:
    text, pos = _close_url_link(m.group(0), state.src, m.start(), m.end(), bool(state.brackets))
    if state.in_link or state.depth >= inline.max_nested_level:
        inline.process_text(text, state)
        return pos
    state.append_token(
        {
            "type": "link",
            "children": [{"type": "text", "raw": text}],
            "attrs": {"url": escape_url(text)},
            "_autolink": text,
        }
    )
    return pos


def url(md: "Markdown") -> None:
    md.inline.register("url_link", URL_LINK_PATTERN, parse_url_link)

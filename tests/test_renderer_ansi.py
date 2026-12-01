"""Tests for the ANSI terminal renderer."""
import re

import mistune

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def render(text: str, plugins=None, color: bool = True) -> str:
    md = mistune.create_markdown(
        renderer=mistune.ANSIRenderer(color=color),
        plugins=plugins or [],
    )
    return md(text)


def plain(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_no_color_output_has_no_escape_codes():
    out = render("**bold** and *italic*", color=False)
    assert "\x1b[" not in out
    assert out == "bold and italic"


def test_strong_is_bold():
    out = render("**bold**")
    assert "\x1b[1m" in out
    assert plain(out) == "bold"


def test_emphasis_is_italic():
    out = render("*italic*")
    assert "\x1b[3m" in out
    assert plain(out) == "italic"


def test_heading_has_prefix_and_colour():
    out = render("## Title")
    assert plain(out).startswith("## Title")
    assert "\x1b[1m" in out


def test_link_shows_text_and_url():
    out = plain(render("[docs](https://example.com/a)"))
    assert "docs" in out
    assert "https://example.com/a" in out


def test_codespan_is_styled():
    out = render("`x = 1`")
    assert "\x1b[36m" in out
    assert "x = 1" in plain(out)


def test_code_block_is_indented():
    out = plain(render("```python\nprint(1)\n```"))
    assert "    print(1)" in out
    assert "[python]" in out


def test_unordered_list_markers():
    out = plain(render("- one\n- two"))
    assert "- one" in out
    assert "- two" in out


def test_ordered_list_markers():
    out = plain(render("1. one\n2. two"))
    assert "1. one" in out
    assert "2. two" in out


def test_blockquote_prefix():
    out = plain(render("> quoted line"))
    assert "\u2502 quoted line" in out


def test_thematic_break():
    out = plain(render("---"))
    assert "\u2500" in out


def test_table_renders_grid_with_plugin():
    source = "| name | value |\n|---|---|\n| a | 1 |\n| b | 2 |"
    out = plain(render(source, plugins=["table"]))
    lines = [line for line in out.split("\n") if line.strip()]
    assert len(lines) >= 4
    assert "name" in lines[0] and "value" in lines[0]
    assert "|" in lines[0]


def test_task_list_markers():
    out = plain(render("- [x] done\n- [ ] todo", plugins=["task_lists"]))
    assert "[x] done" in out
    assert "[ ] todo" in out


def test_strikethrough_plugin():
    out = plain(render("~~gone~~", plugins=["strikethrough"]))
    assert "gone" in out


def test_paragraphs_are_separated_by_single_blank_line():
    out = plain(render("first paragraph\n\nsecond paragraph"))
    assert "first paragraph\n\nsecond paragraph" in out


def test_ansi_renderer_is_exported():
    assert mistune.ANSIRenderer is not None
    assert "ANSIRenderer" in mistune.__all__

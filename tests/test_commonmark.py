import mistune
from tests import BaseTestCase, normalize_html


class TestCommonMark(BaseTestCase):
    markdown = mistune.create_markdown(
        renderer=mistune.HTMLRenderer(escape=False, allow_harmful_protocols=True),
    )

    def assert_case(self, n, text, html):
        result = self.markdown(text)
        self.assertEqual(normalize_html(result), normalize_html(html))

    def test_commonmark_0312_inline_html_comments(self):
        cases = [
            (
                "foo <!-- this is a --\ncomment - with hyphens -->\n",
                "<p>foo <!-- this is a --\ncomment - with hyphens --></p>\n",
                "<p>foo &lt;!-- this is a --\ncomment - with hyphens --&gt;</p>\n",
            ),
            (
                "foo <!--> foo -->\n\nfoo <!---> foo -->\n",
                "<p>foo <!--> foo --&gt;</p>\n<p>foo <!---> foo --&gt;</p>\n",
                "<p>foo &lt;!--&gt; foo --&gt;</p>\n<p>foo &lt;!---&gt; foo --&gt;</p>\n",
            ),
        ]
        escaped_markdown = mistune.create_markdown()
        for text, raw_html, escaped_html in cases:
            with self.subTest(text=text):
                self.assertEqual(self.markdown(text), raw_html)
                self.assertEqual(escaped_markdown(text), escaped_html)

    def test_html_block_type1_case_insensitive_end_tag(self):
        cases = [
            ("<pre>\nfoo\n</PRE>\n\nbar\n", "<pre>\nfoo\n</PRE>\n\n<p>bar</p>\n"),
            (
                "<script>\nvar x = 1;\n</SCRIPT>\n\nbar\n",
                "<script>\nvar x = 1;\n</SCRIPT>\n\n<p>bar</p>\n",
            ),
            (
                "<style>\nbody {}\n</Style>\n\nbar\n",
                "<style>\nbody {}\n</Style>\n\n<p>bar</p>\n",
            ),
            (
                "<textarea>\nfoo\n</TEXTAREA>\n\nbar\n",
                "<textarea>\nfoo\n</TEXTAREA>\n\n<p>bar</p>\n",
            ),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(self.markdown(text), expected)

    def test_html_block_type1_rejects_non_ascii_case_fold(self):
        cases = [
            "<script>\nvar x = 1;\n</\u017fcript>\n\nbar\n",
            "<script>\nvar x = 1;\n</scr\u0131pt>\n\nbar\n",
            "<style>\nbody {}\n</\u017ftyle>\n\nbar\n",
        ]
        for text in cases:
            with self.subTest(text=text):
                self.assertEqual(self.markdown(text), text + "\n")

    def test_parse_html_to_end_default_case_sensitive(self):
        from mistune.block_parser import _parse_html_to_end
        from mistune.core import BlockState

        state = BlockState()
        state.process("<!--\nfoo\nEND\n\nbar\n")
        end_pos = _parse_html_to_end(state, "end", 0)
        self.assertEqual(end_pos, state.cursor_max)
        self.assertEqual(state.tokens, [{"type": "block_html", "raw": state.src}])

        state_exact = BlockState()
        state_exact.process("<!--\nfoo\nend\n\nbar\n")
        end_pos_exact = _parse_html_to_end(state_exact, "end", 0)
        self.assertEqual(end_pos_exact, len("<!--\nfoo\nend\n"))
        self.assertEqual(
            state_exact.tokens,
            [{"type": "block_html", "raw": "<!--\nfoo\nend\n"}],
        )


TestCommonMark.load_fixtures("commonmark.json")

from mistune import create_markdown
from mistune.plugins.math import math_in_list, math_in_quote
from mistune.plugins.table import table_in_list, table_in_quote
from tests import BaseTestCase


def load_plugin(plugin_name):
    md1 = create_markdown(escape=False, plugins=[plugin_name])
    md2 = create_markdown(escape=False, plugins=[plugin_name, "speedup"])

    class TestPlugin1(BaseTestCase):
        parse = md1

    class TestPlugin2(BaseTestCase):
        parse = md2

    TestPlugin1.load_fixtures(plugin_name + ".txt")
    TestPlugin2.load_fixtures(plugin_name + ".txt")
    globals()["TestPlugin1_" + plugin_name] = TestPlugin1
    globals()["TestPlugin2_" + plugin_name] = TestPlugin2


load_plugin("url")
load_plugin("strikethrough")
load_plugin("mark")
load_plugin("insert")
load_plugin("superscript")
load_plugin("subscript")
load_plugin("task_lists")
load_plugin("table")
load_plugin("def_list")
load_plugin("footnotes")
load_plugin("abbr")
load_plugin("math")
load_plugin("ruby")
load_plugin("spoiler")


class TestExtraPlugins(BaseTestCase):
    def test_table_in_list(self):
        text = """- Cell | Cell\n  ---- | ----\n   1  |  2\n"""
        md1 = create_markdown(escape=False)
        md2 = create_markdown(escape=False, plugins=["table", table_in_list])
        self.assertNotIn("<table>", md1(text))
        self.assertIn("<table>", md2(text))

    def test_table_in_quote(self):
        text = """> Cell | Cell\n> ---- | ----\n>  1  |  2\n"""
        md1 = create_markdown(escape=False)
        md2 = create_markdown(escape=False, plugins=["table", table_in_quote])
        self.assertNotIn("<table>", md1(text))
        self.assertIn("<table>", md2(text))

    def test_math_in_list(self):
        text = """- $$\n  foo\n  $$\n"""
        md1 = create_markdown(escape=False)
        md2 = create_markdown(escape=False, plugins=["math", math_in_list])
        self.assertNotIn('class="math"', md1(text))
        self.assertIn('class="math"', md2(text))

    def test_math_in_quote(self):
        text = """> $$\n> foo\n> $$\n"""
        md1 = create_markdown(escape=False)
        md2 = create_markdown(escape=False, plugins=["math", math_in_quote])
        self.assertNotIn('class="math"', md1(text))
        self.assertIn('class="math"', md2(text))


class TestFootnoteReferenceDefinitions(BaseTestCase):
    def test_definition_before_another_paragraph(self):
        text = (
            "Text[^one].\n\n[^one]: See [link][ref].\n\n"
            "    [ref]: /url\n\n    Final paragraph.\n"
        )
        result = create_markdown(plugins=["footnotes"])(text)
        self.assertIn('<a href="/url">link</a>', result)
        self.assertIn("Final paragraph.", result)
        self.assertNotIn("[ref]", result)

    def test_definition_at_end_of_footnote(self):
        text = "Text[^one].\n\n[^one]: See [link][ref].\n\n    [ref]: /url\n"
        result = create_markdown(plugins=["footnotes"])(text)
        self.assertIn('<a href="/url">link</a>', result)
        self.assertNotIn("[ref]", result)

    def test_existing_document_definition_takes_precedence(self):
        text = (
            "Text[^one].\n\n[ref]: /original\n\n"
            "[^one]: See [link][ref].\n\n    [ref]: /replacement\n"
        )
        result = create_markdown(plugins=["footnotes"])(text)
        self.assertIn('<a href="/original">link</a>', result)
        self.assertNotIn("replacement", result)

    def test_missing_reference_stays_literal(self):
        text = "Text[^one].\n\n[^one]: See [link][missing].\n\n    Another paragraph.\n"
        result = create_markdown(plugins=["footnotes"])(text)
        self.assertIn("[link][missing]", result)


class TestAbbreviationRuns(BaseTestCase):
    def test_longest_label_across_inline_fragments(self):
        md = create_markdown(plugins=["abbr"])
        result = md("HTTP_2 and HTTP and HTTP_2.\n\n*[HTTP]: short\n*[HTTP_2]: long")
        self.assertEqual(
            result,
            '<p><abbr title="long">HTTP_2</abbr> and <abbr title="short">HTTP</abbr> '
            'and <abbr title="long">HTTP_2</abbr>.</p>\n',
        )

    def test_abbreviations_in_emphasis_and_link_labels(self):
        md = create_markdown(plugins=["abbr"])
        result = md("**A_B_C** [A_B_C](/ref) `A_B_C`\n\n*[A_B_C]: letters")
        abbr = '<abbr title="letters">A_B_C</abbr>'
        self.assertEqual(result, f'<p><strong>{abbr}</strong> <a href="/ref">{abbr}</a> <code>A_B_C</code></p>\n')

    def test_escapes_surrounding_a_split_label(self):
        md = create_markdown(plugins=["abbr"])
        result = md(r"\*A\_B\* and *normal*" + "\n\n*[A_B]: pair")
        self.assertEqual(result, '<p>*<abbr title="pair">A_B</abbr>* and <em>normal</em></p>\n')

    def test_no_match_across_non_text_tokens(self):
        md = create_markdown(renderer="ast", plugins=["abbr"])
        result = md("A`_`B A_B\n\n*[A_B]: pair")
        children = result[0]["children"]
        self.assertEqual([child["type"] for child in children], ["text", "codespan", "text", "abbr"])
        self.assertEqual(children[-1]["attrs"], {"title": "pair"})

    def test_link_label_respects_max_nested_level(self):
        md = create_markdown(renderer="ast", plugins=["abbr"])
        md.inline.max_nested_level = 1
        result = md("[A_B](/ref) A_B\n\n*[A_B]: pair")
        link, space, abbr = result[0]["children"]
        self.assertEqual(link["children"], [{"type": "text", "raw": "A_B"}])
        self.assertEqual(abbr["type"], "abbr")

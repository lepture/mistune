from mistune import HTMLRenderer, create_markdown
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


ONE_REF = "Once[^a].\n\n[^a]: Note."
TWO_REFS = "First[^a] and second[^a].\n\n[^a]: Note."


class DocumentedFootnoteItem(HTMLRenderer):
    # signature listed in docs/renderers.rst
    def footnote_item(self, text, key, index):
        return '<li id="fn-' + str(index) + '">' + text + "</li>"


class DocumentedFootnoteRef(HTMLRenderer):
    # signature listed in docs/renderers.rst
    def footnote_ref(self, key, index):
        return '<sup id="r' + str(index) + '">' + str(index) + "</sup>"


class TestFootnoteRendererOverrides(BaseTestCase):
    def render(self, renderer, text):
        return create_markdown(renderer=renderer, plugins=["footnotes"])(text)

    def test_footnote_item_override(self):
        for text in (ONE_REF, TWO_REFS):
            result = self.render(DocumentedFootnoteItem(), text)
            self.assertIn('<li id="fn-1"><p>Note.</p>\n</li>', result)
            self.assertNotIn("fnref-1-2", result)

    def test_footnote_ref_override(self):
        result = self.render(DocumentedFootnoteRef(), ONE_REF)
        self.assertIn('<sup id="r1">1</sup>', result)
        self.assertIn('<a href="#fnref-1" class="footnote">', result)

        result = self.render(DocumentedFootnoteRef(), TWO_REFS)
        self.assertEqual(result.count('<sup id="r1">1</sup>'), 2)
        # the default footnote_item must not link to ids the override never wrote
        self.assertIn('<a href="#fnref-1" class="footnote">', result)
        self.assertNotIn("fnref-1-2", result)

    def test_both_overridden(self):
        class Both(DocumentedFootnoteItem, DocumentedFootnoteRef):
            pass

        for text in (ONE_REF, TWO_REFS):
            result = self.render(Both(), text)
            self.assertIn('<sup id="r1">1</sup>', result)
            self.assertIn('<li id="fn-1">', result)

    def test_registered_functions(self):
        def footnote_item(renderer, text, key, index):
            return '<li id="fn-' + str(index) + '">' + text + "</li>"

        def footnote_ref(renderer, key, index):
            return '<sup id="r' + str(index) + '">' + str(index) + "</sup>"

        for name, func, expected in (
            ("footnote_item", footnote_item, '<li id="fn-1"><p>Note.</p>\n</li>'),
            ("footnote_ref", footnote_ref, '<sup id="r1">1</sup>'),
        ):
            md = create_markdown(plugins=["footnotes"])
            md.renderer.register(name, func)
            for text in (ONE_REF, TWO_REFS):
                self.assertIn(expected, md(text))

    def test_override_registered_after_first_render(self):
        md = create_markdown(plugins=["footnotes"])
        self.assertIn('id="fnref-1-2"', md(TWO_REFS))

        def footnote_item(renderer, text, key, index):
            return '<li id="fn-' + str(index) + '">' + text + "</li>"

        md.renderer.register("footnote_item", footnote_item)
        result = md(TWO_REFS)
        self.assertIn('<li id="fn-1"><p>Note.</p>\n</li>', result)
        self.assertNotIn("fnref-1-2", result)

    def test_unrelated_overrides_keep_unique_ids(self):
        class Paragraphs(HTMLRenderer):
            def paragraph(self, text):
                return "<p class='x'>" + text + "</p>\n"

        class Section(HTMLRenderer):
            def footnotes(self, text):
                return "<footer>" + text + "</footer>"

        for renderer in (HTMLRenderer(), Paragraphs(), Section()):
            result = self.render(renderer, TWO_REFS)
            self.assertIn('id="fnref-1-2"', result)
            self.assertIn('<a href="#fnref-1-2" class="footnote">', result)

    def test_ast_marks_repeated_references(self):
        md = create_markdown(renderer="ast", plugins=["footnotes"])
        refs = [t["attrs"] for t in md(TWO_REFS)[0]["children"] if t["type"] == "footnote_ref"]
        self.assertEqual(refs, [{"index": 1}, {"index": 1, "occurrence": 2}])

import io
import os
import sys
import shutil

import textwrap
from unittest import TestCase

from mwc.counter import count_each_word, count_words_by_heading, count_words_in_markdown
from mwc.cli import get_count, main

try:
    # Python 3.4+ should use builtin unittest.mock not mock package
    from unittest.mock import patch
except ImportError:
    from mock import patch


class TestMWC(TestCase):

    def test_single_markdown_file(self):
        # Test single markdown file
        with open("test.md", "w+") as f:
            f.write("this is a markdown file!")
        testargs = ["mwc.cli", "test.md"]
        with patch.object(sys, 'argv', testargs), patch('sys.stdout', new_callable=io.StringIO) as stdout:
            # The return value of main() becomes the exit code of the installed `mwc` command
            self.assertIsNone(main())
        self.assertEqual(stdout.getvalue().splitlines()[-1], "5")
        self.assertEqual(get_count(["test.md"]), 5)
        os.remove("test.md")

    def test_multiple_markdown_files(self):
        # Test multiple files in folder
        if os.path.exists("test"):
            shutil.rmtree("test")
        os.mkdir("test")
        with open("test/test1.md", "w+") as f:
            f.write("this is a markdown file!")
        with open("test/test2.md", "w+") as f:
            f.write("this is a markdown file number 2!")
        testargs = ["mwc.cli", "test/test1.md", "test/test2.md"]
        with patch.object(sys, 'argv', testargs), patch('sys.stdout', new_callable=io.StringIO) as stdout:
            # The return value of main() becomes the exit code of the installed `mwc` command
            self.assertIsNone(main())
        self.assertEqual(stdout.getvalue().splitlines()[-1], "12")
        shutil.rmtree("test")

    def test_file_does_not_exist(self):
        # Test if program works when file or folder doesn't exist
        testargs = ["mwc.cli", "something.md"]
        with patch.object(sys, 'argv', testargs), self.assertRaises(SystemExit) as error:
            main()
        self.assertIn("something.md", error.exception.code)

    def test_file_is_not_utf8(self):
        with open("latin1.md", "wb") as f:
            f.write("café".encode("latin-1"))
        testargs = ["mwc.cli", "latin1.md"]
        with patch.object(sys, 'argv', testargs), self.assertRaises(SystemExit) as error:
            main()
        self.assertIn("latin1.md", error.exception.code)
        os.remove("latin1.md")

    def test_help(self):
        for flag in ("-h", "--help"):
            with patch.object(sys, 'argv', ["mwc.cli", flag]), \
                    patch('sys.stdout', new_callable=io.StringIO) as stdout, \
                    self.assertRaises(SystemExit) as error:
                main()
            self.assertEqual(error.exception.code, 0)
            self.assertIn("usage: mwc", stdout.getvalue())

    def test_no_arguments(self):
        with patch.object(sys, 'argv', ["mwc.cli"]), patch('sys.stderr', new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as error:
                main()
        self.assertEqual(error.exception.code, 2)

    def test_simple_text(self):
        text = textwrap.dedent("""
test a b    c
        """)
        self.assertEqual(count_words_in_markdown(text), 4)

    def test_headings(self):
        text = textwrap.dedent("""
# H1
## H2
### H3

H1
-----

H1
=====

### My Great Heading {#custom-id}
        """)
        self.assertEqual(count_words_in_markdown(text), 8)

    def test_inline(self):
        text = textwrap.dedent("""
**bold text**
*italicized text*
`test`
~~test~~
        """)
        self.assertEqual(count_words_in_markdown(text), 6)

    def test_comments(self):
        text = textwrap.dedent("""
<!-- Test -->
<!-- > Test -->
<!--

Test

-->

Test
        """)
        self.assertEqual(count_words_in_markdown(text), 1)

    def test_quote(self):
        text = textwrap.dedent("""
> blockquote
        """)
        self.assertEqual(count_words_in_markdown(text), 1)

    def test_enumeration(self):
        text = textwrap.dedent("""
1. foo
2. bar
#. smart item
        """)
        self.assertEqual(count_words_in_markdown(text), 4)

    def test_bullet_points(self):
        text = textwrap.dedent("""
- foo
- bar
        """)
        self.assertEqual(count_words_in_markdown(text), 2)

    def test_nested_bullet_points(self):
        text = textwrap.dedent("""
- foo
- bar
    - test
        """)
        self.assertEqual(count_words_in_markdown(text), 3)

    def test_nested_star_bullet_points(self):
        text = textwrap.dedent("""
- foo
- bar
    * test
        * baz
        """)
        self.assertEqual(count_words_in_markdown(text), 4)

    def test_indented_code_block(self):
        text = textwrap.dedent("""
foo bar

    test code
        """)
        self.assertEqual(count_words_in_markdown(text), 2)

    def test_code_block(self):
        text = textwrap.dedent("""
        ```
test
        ```
        """)
        self.assertEqual(count_words_in_markdown(text), 1)

    def test_link(self):
        text = textwrap.dedent("""
Some [linked text](https://google.com/).
        """)
        self.assertEqual(count_words_in_markdown(text), 3)

    def test_image(self):
        text = textwrap.dedent("""
test

![test](images1)

![blah](images2)

test
        """)
        self.assertEqual(count_words_in_markdown(text), 2)

    def test_footnote(self):
        text = textwrap.dedent("""
MWC is great [1].

[1] source footnote
[1](do count this one please)

Followup text
        """)
        self.assertEqual(count_words_in_markdown(text), 10)

    def test_html_tags(self):
        text = textwrap.dedent("""
test

<br>
<span>test</span>

test
        """)
        self.assertEqual(count_words_in_markdown(text), 3)

    def test_custom_header_tags(self):
        text = textwrap.dedent("""
## header1 {#header1}
foo bar
## header2 {#header2}
        """)
        self.assertEqual(count_words_in_markdown(text), 4)

    def assert_counts(self, cases):
        for text, count in cases:
            with self.subTest(text=text):
                self.assertEqual(count_words_in_markdown(text), count)

    def test_less_than_sign(self):
        self.assert_counts([
            ("if a < b then\n\nmany words here\n\n> quoted text", 9),
            ("when 0 < k < 1 and c > d ok", 8),
            ("x <- y and z -> w", 5),
        ])

    def test_multiline_html(self):
        self.assert_counts([
            ('one <img\n    src="a.png"\n    alt="some > words"\n> two', 2),
            ("<input disabled>one</input >\n<https://example.com> two <br/>", 2),
            ('<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01//EN">\none', 1),
            ("one\n<!--\n> hidden words\n\nmore\n-->\ntwo", 2),
            ("`<!--open` a comment\n\nand close it with `-->`", 7),
        ])

    def test_indented_text_in_lists(self):
        self.assert_counts([
            ("- one two\n  three four", 4),
            ("1. one two\n   three four", 4),
            ("- one\n    1. two three\n    + four", 4),
            ("- one\n\n    second paragraph", 3),
            ("- one\n\n        indented code\n\ntwo", 2),
            ("- one\n\ntwo\n\n    indented code", 2),
            ("one two\n  three four", 4),
        ])

    def test_raw_blocks(self):
        for text, count, count_with_code in [
            ("```python\nif x\n\n    return y\n```\none", 1, 5),
            ("- one\n\n  ~~~\n  some code\n  ~~~\n\n  two", 2, 4),
            ("1. ```bash\n   some code\n   ```\n2. one\n\ntwo", 2, 4),
            ("<pre>\nsome code\n</pre>\none", 1, 3),
            ("<pre>\nsome code</pre> one <pre></pre>\ntwo", 2, 4),
            ("one\n\n    some code", 1, 3),
            ("> one\n> ```\n> # some code\n> ```\n> two\n\nthree", 3, 5),
            ("> one\n>\n>     some code\n>\n> - two\n>\n>   three", 3, 5),
            (">> ```\n>> some code\n> one\n\ntwo", 2, 4),
            ("- > ```\n  > some code\n  > ```\n  > one\n\n  two", 2, 4),
            ("<pre>\n> ```\n> </pre>\none", 1, 1),
            (">" * 1000 + " one", 1, 1),
            ("> one two\n> [12] three\n\n> [Name]: four", 5, 5),
        ]:
            with self.subTest(text=text):
                self.assertEqual(count_words_in_markdown(text), count)
                self.assertEqual(count_words_in_markdown(text, include_code=True), count_with_code)

    def test_math(self):
        self.assert_counts([
            ("$$\n  a = b\n$$\n\n  one two", 2),
            ("$$a = b$$ one $x + y$, two $z$", 2),
            ("costs $5 and $10, or $5-$10", 6),
            ("one \\$x and y$ two", 5),
            ("one$$ two\n\nthree$$ four", 4),
            ("Set `$HOME` and `$PATH` or `foo$` first", 7),
            ("$USER's home is /home/$USER here", 5),
            ("one $`x + y`$, two ($`z`$)", 2),
            ("Not `^a.$`, but `$b` (`$`-sign) or `$`—one—`$(c)`", 8),
            ("Use ``a`b`` or `c$`, but not (`$d`)", 7),
            ("Some `wrapped\ncode` or `c$`, but not (`$d`)", 8),
        ])

    def test_blank_line_with_spaces(self):
        self.assert_counts([("one two\n\n    \nthree four", 4)])

    def test_lines_starting_with_brackets(self):
        self.assert_counts([
            ("[Editor] wrote this text", 4),
            ("[my link][ref] and more words", 5),
            ("[note]\nnext line here", 4),
            ("one\n\n[ref]: https://example.com\n[^1]: a note\n    with more text\n\ntwo", 2),
            ("[![build status][badge]][link]\n\none\n\n[badge]: a.png\n[link]: url", 1),
            ("[#12][Thanks to someone] for this", 5),
            ("as shown by\n[12] that models work\n[^1] and more\n[^1]: a note\n[2] another", 8),
            ("References\n---\n[1] a note\n[2] another\n\n***\n[3] another", 1),
            ("[Name]: one two\nthree\n[a, b]: four or five", 9),
            ("[a]: url 'some title'\n[b]: <some url> (title)\n[//]: # (some\n  comment)\n[c]:\n  url\n\none", 1),
        ])

    def test_text_after_header_id(self):
        self.assert_counts([("# One {#one} two {three}", 3)])

    def test_punctuation_between_spaces(self):
        self.assert_counts([("one — two & three … 🎉 → four", 4)])

    def test_joined_words(self):
        self.assert_counts([
            ("one—two well-known and/or 2010–2015", 5),
            ("one&nbsp;two AT&amp;T &lt;br&gt; &mdash;", 4),
        ])

    def test_chinese_and_japanese(self):
        self.assert_counts([
            ("这是一个测试，很好。", 8),
            ("Python语言 テスト", 6),
            ("公式$x$是", 3),
            ("한국어 문장", 2),
        ])

    def test_link_target(self):
        self.assert_counts([
            ("[one](https://example.com/中文—a) two", 2),
            ("[2024](https://example.com) and [](https://example.com)", 2),
            ("[one][some reference] two [three][Some\nreference]\n\n\t[some reference]: url", 3),
            ("[one][some words] two", 3),
            ("The `][` thing\n\nand a [link](x)", 5),
        ])

    def test_footnote_reference(self):
        self.assert_counts([("one[^1] two [^note] three [2]", 3), ("match `[^abc]`", 2)])

    def test_task_list(self):
        self.assert_counts([("- [ ] do it\n- [x] done it\n1. [X] three", 5)])

    def test_link_title(self):
        self.assert_counts([("[one](https://example.com \"some title\") two [three](a_(b) 'title')", 3)])

    def test_numbers_with_periods(self):
        self.assert_counts([
            ("It was 2024. Then more", 5),
            ("1. one\n2. two\n\n## 1.2. three\n\n> 3. four\n\n**4.** five", 5),
            ("pi is 3.14", 3),
            ("1) one\n2) two", 2),
        ])

    def test_front_matter(self):
        self.assert_counts([
            ("---\ntitle: Some title\ntags:\n  - a\n\ndate: 2024\n---\none two", 2),
            ("---\n\nNote: one\n\n---\ntwo", 3),
            ("---\nNote: one\nplain text\n---\ntwo", 5),
        ])

    def test_toml_front_matter(self):
        self.assert_counts([("+++\ntitle = \"Some title\"\n\n[params]\n+++\none two", 2)])

    def test_reference_image(self):
        self.assert_counts([
            ("![some text][image] one ![some text][]\n\n[image]: a.png", 1),
            ("![Some logo] one [![some logo]](url)\n\n[some logo]: logo.png", 1),
            ("![logo]\n    one two\n\n[logo]: logo.png", 2),
            ("Use `vec![1, 2]` or `![` and `]`", 5),
        ])

    def test_alert(self):
        self.assert_counts([("> [!NOTE]\n> one two\n\n> [!tip] three", 3)])

    def test_shortcode(self):
        self.assert_counts([
            ('{{< figure src="a.png"\n    title="Some title" >}}\n\none', 1),
            ("{{% note %}}\none two\n{{% /note %}}", 2),
        ])

    def test_mdx_import(self):
        self.assert_counts([
            ("import './style.css'\nimport Chart, { Bar } from \"./chart.js\";\n\none", 1),
            ("They\nimport tea from 'China'", 5),
            ("import tea from 'China' today", 5),
        ])

    def test_count_by_heading(self):
        for text, sections in [
            ("", []),
            ("one\n# Two ##\nthree\n## 1. Four {#id}\n", [(0, None, 1), (1, "Two", 2), (2, "1. Four", 1)]),
            ("One\n===\n\nTwo\n---\nthree", [(1, "One", 1), (2, "Two", 2)]),
            ("#\none\n\n#two", [(1, "", 2)]),
            ("- one\n  two\n---\n> three\n---", [(0, None, 3)]),
            ("one\n```\n# two\n```\n---", [(0, None, 1)]),
            ("<div>\none\n</div>\n---\n---", [(0, None, 1)]),
            ("{{< note\n# one >}}\ntwo", [(0, None, 1)]),
            ("# [1.0][v1]\n## f(int[][] a[, b][, c])\n\n[v1]: url",
             [(1, "[1.0]", 1), (2, "f(int[][] a[, b][, c])", 4)]),
        ]:
            with self.subTest(text=text):
                self.assertEqual(count_words_by_heading(text), sections)
        self.assertEqual(count_words_by_heading("# One\n```\n# two\n```", include_code=True), [(1, "One", 2)])

    def test_count_each_word(self):
        self.assertEqual(count_each_word("Well-known, **well-known** _don't_ [Don't](url) & 中文中"),
                         {"well-known": 2, "don't": 2, "中": 2, "文": 1})
        self.assertEqual(count_each_word("a[i][j].b c[0][1].d"), {"a[i][j].b": 1, "c.d": 1})
        self.assertEqual(count_each_word("(हिन्दी)"), {"हिन्दी": 1})

    def test_byte_order_mark(self):
        self.assert_counts([("\ufeff# One", 1)])

    def test_empty_text(self):
        self.assert_counts([("", 0), ("\n  \n", 0)])

    def test_tabs_and_windows_line_endings(self):
        self.assert_counts([
            ("- one\n\t- two\n\n\tthree\n", 3),
            ("one\n\n\tindented code\n", 1),
            ("one\r\n\r\n    indented code\r\n\r\ntwo\r\n", 2),
        ])

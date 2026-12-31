"""End-to-end tests, which run the installed `mwc` command. Run `pip install .` first, or they are skipped."""
import json
import os
import shutil
import subprocess
import sysconfig
import tempfile
from unittest import TestCase, skipUnless

MWC = shutil.which("mwc", path=sysconfig.get_path("scripts"))
EXAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "example.md")


@skipUnless(MWC, "the mwc command is not installed in this environment")
class TestInstalledCommand(TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def write(self, name, content):
        with open(os.path.join(self.folder, name), "wb") as f:
            f.write(content)

    def run_command(self, *args, stdin=None, env=None):
        # Run outside the repository, so that the installed package is used and not the local one
        return subprocess.run([MWC] + list(args), cwd=self.folder, input=stdin, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding="utf-8", timeout=60)

    def run_mwc(self, *args, **kwargs):
        result = self.run_command(*args, **kwargs)
        self.assertEqual(result.stderr, "")
        return result.returncode, result.stdout.splitlines()

    def test_single_file(self):
        self.write("one.md", b"# One\n\ntwo three\n")
        self.assertEqual(self.run_mwc("one.md"), (0, ["Number of words in file one.md", "3"]))

    def test_multiple_files(self):
        self.write("one.md", b"one")
        self.write("two.md", b"one two")
        self.assertEqual(self.run_mwc("one.md", "two.md"),
                         (0, ["one.md: 1", "two.md: 2", "Words across 2 files", "3"]))

    def test_folder(self):
        for name in ("b.md", "a.MD", "notes.txt", ".hidden.md", "sub/c.mdx", ".git/d.md"):
            path = os.path.join("docs", *name.split("/"))
            os.makedirs(os.path.join(self.folder, os.path.dirname(path)), exist_ok=True)
            self.write(path, b"one")
        code, lines = self.run_mwc("docs")
        self.assertEqual(code, 0)
        self.assertCountEqual(lines[:-2], [os.path.join("docs", "a.MD") + ": 1", os.path.join("docs", "b.md") + ": 1",
                                           os.path.join("docs", "sub", "c.mdx") + ": 1"])
        self.assertEqual(lines[-2:], ["Words across 3 files", "3"])

    def test_standard_input(self):
        self.assertEqual(self.run_mwc("-", stdin="# Één\n\ntwee"), (0, ["Number of words in file -", "2"]))

    def test_quiet(self):
        self.write("one.md", b"one")
        self.write("two.md", b"one two")
        self.assertEqual(self.run_mwc("--quiet", "one.md", "two.md"), (0, ["3"]))

    def test_json(self):
        self.write("one.md", b"one")
        self.write("two.md", b"one two")
        code, lines = self.run_mwc("--json", "one.md", "two.md")
        self.assertEqual((code, json.loads("\n".join(lines))), (0, {
            "words": 3,
            "files": [{"file": "one.md", "words": 1}, {"file": "two.md", "words": 2}],
        }))

    def test_limits(self):
        self.write("one.md", b"one two three")
        for args, code, message in [
            (["--min", "3", "--max", "3"], 0, ""),
            (["--min", "4"], 1, "Too few words: 3, but the minimum is 4"),
            (["--max", "0"], 1, "Too many words: 3, but the maximum is 0"),
        ]:
            with self.subTest(args=args):
                result = self.run_command("--quiet", *args, "one.md")
                self.assertEqual((result.returncode, result.stdout, result.stderr.strip()), (code, "3\n", message))

    def test_reading_time(self):
        self.write("one.md", b"one two three")
        self.assertEqual(self.run_mwc("--wpm", "2", "one.md"),
                         (0, ["Reading time in minutes: 2", "Number of words in file one.md", "3"]))

    def test_headings(self):
        self.write("one.md", b"# One\n\ntwo\n\n## Three\n")
        self.write("two.md", b"one\n")
        self.assertEqual(self.run_mwc("--headings", "one.md", "two.md"), (0, [
            "one.md: 3", "  One: 2", "    Three: 1", "two.md: 1", "(no heading): 1", "Words across 2 files", "4"]))
        code, lines = self.run_mwc("--headings", "--json", "two.md")
        self.assertEqual(json.loads("\n".join(lines))["files"][0]["headings"],
                         [{"level": 0, "title": None, "words": 1}])

    def test_unsupported_characters_in_output(self):
        self.write("one.md", "# ⬇ One".encode("utf-8"))
        env = {**os.environ, "PYTHONIOENCODING": "ascii"}
        self.assertEqual(self.run_mwc("--headings", "one.md", env=env),
                         (0, ["  ? One: 1", "Number of words in file one.md", "1"]))

    def test_top(self):
        self.write("one.md", b"One two, *two* three")
        self.write("two.md", b"three (two) 'three' three")
        self.assertEqual(self.run_mwc("--top", "2", "one.md", "two.md"), (0, [
            "one.md: 4", "two.md: 4", "Most used words:", "  three: 4", "  two: 3", "Words across 2 files", "8"]))
        code, lines = self.run_mwc("--json", "--top", "1", "two.md")
        self.assertEqual(json.loads("\n".join(lines))["top"], [{"word": "three", "count": 3}])

    def test_empty_file(self):
        self.write("empty.md", b"")
        self.assertEqual(self.run_mwc("empty.md"), (0, ["Number of words in file empty.md", "0"]))

    def test_utf8_file_with_windows_line_endings(self):
        self.write("windows.md", "\ufeff# Café ⬇\r\n\r\n- één\r\n  twee\r\n".encode("utf-8"))
        self.assertEqual(self.run_mwc("windows.md"), (0, ["Number of words in file windows.md", "3"]))

    def test_example_document(self):
        # Heading, paragraph, numbered list, task list, quote, table and last sentence
        expected = 2 + 11 + 16 + 2 + 10 + 4 + 6
        code, lines = self.run_mwc(EXAMPLE)
        self.assertEqual((code, lines[-1]), (0, str(expected)))

    def test_help(self):
        code, lines = self.run_mwc("--help")
        self.assertEqual(code, 0)
        self.assertTrue(lines[0].startswith("usage: mwc"), lines[0])

    def test_include_code(self):
        self.write("code.md", b"one\n\n```\nsome code\n```\n")
        self.assertEqual(self.run_mwc("code.md")[1][-1], "1")
        self.assertEqual(self.run_mwc("code.md", "--include-code", "code.md")[1][-1], "6")

    def test_errors(self):
        self.write("latin1.md", "café".encode("latin-1"))
        os.mkdir(os.path.join(self.folder, "folder"))
        for args, code, message in [
            ([], 2, "required: FILE"),
            (["--wpm", "0", "one.md"], 2, "argument --wpm: must be at least 1"),
            (["missing.md"], 1, "missing.md could not be opened"),
            (["folder"], 1, "folder has no Markdown files"),
            (["latin1.md"], 1, "latin1.md could not be read"),
        ]:
            with self.subTest(args=args):
                result = self.run_command(*args)
                self.assertEqual((result.returncode, result.stdout), (code, ""))
                self.assertIn(message, result.stderr)

    def test_package_description(self):
        from importlib.metadata import metadata

        package = metadata("markdown-word-count")
        self.assertIn("⬇ Markdown Word Count", package.get_payload() or package["Description"])

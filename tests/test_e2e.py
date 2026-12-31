"""End-to-end tests, which run the installed `mwc` command. Run `pip install .` first, or they are skipped."""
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

    def run_command(self, *args):
        # Run outside the repository, so that the installed package is used and not the local one
        return subprocess.run([MWC] + list(args), cwd=self.folder, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True, timeout=60)

    def run_mwc(self, *args):
        result = self.run_command(*args)
        self.assertEqual(result.stderr, "")
        return result.returncode, result.stdout.splitlines()

    def test_single_file(self):
        self.write("one.md", b"# One\n\ntwo three\n")
        self.assertEqual(self.run_mwc("one.md"), (0, ["Number of words in file one.md", "3"]))

    def test_multiple_files(self):
        self.write("one.md", b"one")
        self.write("two.md", b"one two")
        self.assertEqual(self.run_mwc("one.md", "two.md"), (0, ["Words across 2 files", "3"]))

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
            (["missing.md"], 1, "missing.md could not be opened"),
            (["folder"], 1, "folder could not be opened"),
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

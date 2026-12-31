# ⬇ Markdown Word Count

[![Python package](https://github.com/gandreadis/markdown-word-count/actions/workflows/python-package.yml/badge.svg)](https://github.com/gandreadis/markdown-word-count/actions/workflows/python-package.yml)

A word counter for raw Markdown files, excluding punctuation, footnotes, and special Markdown or HTML tag syntax.

## 💻 Installation

You will need...

- 🐍 Python 3.10 or newer
- 🐑 PIP3 or a [clone](https://github.com/gandreadis/markdown-word-count.git) of this repo.

## ▶ Usage

### Through PIP

The easiest way is to run:

```
pip install markdown-word-count
```

Then, you'll be able to analyze any file by passing its name (relative path) to the `mwc` script:

```
mwc yourfile.md
```

You can also pass in multiple files or folders, to get the count of each file and the total. In folders, all `.md`, `.markdown` and `.mdx` files are counted, including those in subfolders, but not hidden ones.

```
mwc text1.md text2.md
mwc docs
```

Use `-` to read from standard input:

```
cat text1.md | mwc -
```

For scripts, `--quiet` prints only the total, and `--json` prints all counts as JSON.

To check the length of a text, for example in CI, set limits for the total. `mwc` exits with status 1 if they are not met.

```
mwc --min 500 --max 1000 yourfile.md
```

Add `--wpm 200` to show the reading time at 200 words per minute.

Add `--headings` to show the count of the text under each heading. The text under a subheading is only counted there, so these counts add up to the total.

Add `--top 10` to show the ten most used words.

Code blocks are not counted, unless you add `--include-code`.

### Manually

If you want to clone the repo and run the Python script manually, run this in its folder:

```
python -m mwc.cli myfile.md
```

If this doesn't work, try `python3` instead of `python`.

## ⛏ Development

Run this to execute all tests:

```
pip install .
python -m unittest discover
```

The end-to-end tests run the installed `mwc` command. They are skipped if it isn't installed.

## 💬 Ports to Other Programming Languages

- A PHP port can be found [here](https://github.com/Arcesilas/md-word-count), with thanks to [@Arcesilas](https://github.com/Arcesilas)!

# Changelog

## 1.0.0 (2026-12-31)

**Word counts will change for many files.**

No longer counted:
- Code blocks. Lines with little indentation used to count. Use `--include-code` to count all code.
- Math, as in `$x + y$` and `$$...$$`
- Emoji and other symbols standing on their own
- Named footnote references, the label in `[text][some label]`, alt text of images in reference style, list numbers such as `1)`, `[!NOTE]` markers, TOML front matter, Hugo shortcodes and MDX imports

Counted differently:
- Words joined by an em dash or an entity such as `&nbsp;` are separate words.
- Each Chinese character and Japanese kana is a word.
- Text that only looks like a footnote or link definition is no longer dropped, such as a wrapped line that starts with `[12]`, or `[Name]: some words`. Issue references such as `[#123]` count as well.

Command line:
- Folders and standard input (`-`) are accepted.
- With multiple files, the count of each file is shown as well. The last line is still the total.
- New options: `--include-code`, `--quiet`, `--json`, `--headings`, `--top`, `--min`, `--max` and `--wpm`
- Errors go to stderr, and running `mwc` without a file exits with status 2 instead of 1.

## 0.2.0 (2026-12-31)

See the [release notes](https://github.com/gandreadis/markdown-word-count/releases/tag/v0.2.0).

## 0.1.0 (2024-04-15)

See the [release notes](https://github.com/gandreadis/markdown-word-count/releases/tag/v0.1.0).

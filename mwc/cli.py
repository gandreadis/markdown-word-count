#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import os
import sys
from pathlib import Path

from mwc.counter import count_words_in_markdown

EXTENSIONS = ('.md', '.markdown', '.mdx')


def find_files(paths):
    """Replace folders by the Markdown files in them, except for hidden ones."""
    files = []
    for path in paths:
        if not os.path.isdir(path):
            files.append(path)
            continue
        found = [str(file) for file in sorted(Path(path).rglob('*'))
                 if file.suffix.lower() in EXTENSIONS and file.is_file()
                 and not any(part.startswith('.') for part in file.relative_to(path).parts)]
        if not found:
            sys.exit(f'The folder at the given location {path} has no Markdown files')
        files += found
    return files


def read_file(file):
    try:
        with open(0 if file == '-' else file, 'r', encoding='utf8') as f:
            return f.read()
    except OSError:
        sys.exit(f'The file at the given location {file} could not be opened')
    except UnicodeDecodeError:
        sys.exit(f'The file at the given location {file} could not be read, because it is not encoded as UTF-8')


def get_count(files, include_code=False):
    return sum(count_words_in_markdown(read_file(file), include_code) for file in files)


def main():
    parser = argparse.ArgumentParser(prog='mwc', description='Count the words in one or more Markdown files.')
    parser.add_argument('files', nargs='+', metavar='FILE',
                        help='a Markdown file, a folder with Markdown files, or - for standard input')
    parser.add_argument('--include-code', action='store_true', help='count the words in code blocks as well')
    args = parser.parse_intermixed_args()  # Allows options between files

    files = find_files(args.files)
    counts = [get_count([file], args.include_code) for file in files]

    if len(files) == 1:
        print(f"Number of words in file {files[0]}")
    else:
        for file, count in zip(files, counts):
            print(f"{file}: {count}")
        print(f"Words across {len(files)} files")
    print(sum(counts))


if __name__ == '__main__':
    main()

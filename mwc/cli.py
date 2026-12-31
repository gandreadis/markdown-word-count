#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys

from mwc.counter import count_words_in_markdown


def get_count(files):
    count = 0
    for file in files:
        if not os.path.isfile(file):
            print(f'The file at the given location {file} could not be opened')
            sys.exit(1)
        try:
            with open(file, 'r', encoding='utf8') as f:
                markdown = f.read()
        except UnicodeDecodeError:
            print(f'The file at the given location {file} could not be read, because it is not encoded as UTF-8')
            sys.exit(1)
        count += count_words_in_markdown(markdown)

    return count


def main():
    if sys.version_info < (3,):
        print(
            'Python 3 is required. You are using Python 2. You should probably run this script as follows:')
        print('python3 mwc.py')
        sys.exit(1)

    if len(sys.argv) < 2:
        print('Provide the Markdown file to parse as first argument')
        sys.exit(1)

    files = sys.argv[1:]

    if '-h' in files or '--help' in files:
        print('Usage: mwc FILE [FILE ...]')
        print('Count the words in one or more Markdown files.')
        return

    count = get_count(files)

    if len(files) == 1:
        print(f"Number of words in file {files[0]}")
        print(count)
    else:
        print(f"Words across {len(files)} files")
        print(count)


if __name__ == '__main__':
    main()

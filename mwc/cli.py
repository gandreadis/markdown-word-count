#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import sys

from mwc.counter import count_words_in_markdown


def get_count(files, include_code=False):
    count = 0
    for file in files:
        try:
            with open(file, 'r', encoding='utf8') as f:
                markdown = f.read()
        except OSError:
            sys.exit(f'The file at the given location {file} could not be opened')
        except UnicodeDecodeError:
            sys.exit(f'The file at the given location {file} could not be read, because it is not encoded as UTF-8')
        count += count_words_in_markdown(markdown, include_code)

    return count


def main():
    parser = argparse.ArgumentParser(prog='mwc', description='Count the words in one or more Markdown files.')
    parser.add_argument('files', nargs='+', metavar='FILE', help='the Markdown files to count')
    parser.add_argument('--include-code', action='store_true', help='count the words in code blocks as well')
    args = parser.parse_intermixed_args()  # Allows options between files

    count = get_count(args.files, args.include_code)

    if len(args.files) == 1:
        print(f"Number of words in file {args.files[0]}")
        print(count)
    else:
        print(f"Words across {len(args.files)} files")
        print(count)


if __name__ == '__main__':
    main()

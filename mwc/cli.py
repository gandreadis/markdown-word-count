#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

from mwc.counter import count_each_word, count_words_by_heading, count_words_in_markdown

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


def positive_int(text):
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError('must be at least 1')
    return number


def print_details(report):
    files = report['files']
    for file in files:
        if len(files) > 1:
            print(f"{file['file']}: {file['words']}")
        for heading in file.get('headings', []):
            title = heading['title'] or '(no heading)'
            print(f"{'  ' * heading['level']}{title}: {heading['words']}")
    if 'top' in report:
        print('Most used words:')
        for word in report['top']:
            print(f"  {word['word']}: {word['count']}")
    if 'minutes' in report:
        print(f"Reading time in minutes: {report['minutes']}")
    if len(files) == 1:
        print(f"Number of words in file {files[0]['file']}")
    else:
        print(f"Words across {len(files)} files")


def main():
    parser = argparse.ArgumentParser(prog='mwc', description='Count the words in one or more Markdown files.')
    parser.add_argument('files', nargs='+', metavar='FILE',
                        help='a Markdown file, a folder with Markdown files, or - for standard input')
    parser.add_argument('--include-code', action='store_true', help='count the words in code blocks as well')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('-q', '--quiet', action='store_true', help='only print the total')
    output.add_argument('--json', action='store_true', help='print the counts as JSON')
    parser.add_argument('--headings', action='store_true',
                        help='show the count of the text under each heading, without its subheadings')
    parser.add_argument('--top', type=positive_int, metavar='N',
                        help='show the N most used words and how often they are used')
    parser.add_argument('--min', type=int, metavar='N', help='fail if there are fewer than N words in total')
    parser.add_argument('--max', type=int, metavar='N', help='fail if there are more than N words in total')
    parser.add_argument('--wpm', type=positive_int, metavar='N', help='show the reading time, at N words per minute')
    args = parser.parse_intermixed_args()  # Allows options between files

    # On Windows, the output may not support all characters
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')

    files = []
    frequencies = Counter()
    for file in find_files(args.files):
        markdown = read_file(file)
        entry = {'file': file, 'words': count_words_in_markdown(markdown, args.include_code)}
        if args.headings:
            entry['headings'] = [
                {'level': level, 'title': title, 'words': words}
                for level, title, words in count_words_by_heading(markdown, args.include_code)
            ]
        files.append(entry)
        if args.top:
            frequencies.update(count_each_word(markdown, args.include_code))
    words = sum(file['words'] for file in files)
    report = {'words': words, 'files': files}
    if args.top:
        report['top'] = [{'word': word, 'count': count} for word, count in frequencies.most_common(args.top)]
    if args.wpm:
        report['minutes'] = math.ceil(words / args.wpm)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if not args.quiet:
            print_details(report)
        print(words)

    if args.min is not None and words < args.min:
        sys.exit(f'Too few words: {words}, but the minimum is {args.min}')
    if args.max is not None and words > args.max:
        sys.exit(f'Too many words: {words}, but the maximum is {args.max}')


if __name__ == '__main__':
    main()

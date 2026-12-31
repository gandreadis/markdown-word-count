import re
from collections import Counter
from html import unescape
from unicodedata import category

# YAML or TOML metadata at the very start of the file
FRONT_MATTER = re.compile(
    r'\A---[ ]*\n(?=[\w"\'])(?:(?:[\w"\'][^:\n]*:(?:[ ].*)?|[ #}\]-].*|)\n)*?(?:---|\.\.\.)[ ]*(?:\n|\Z)'
    r'|\A\+\+\+[ ]*\n(?:.*\n)*?\+\+\+[ ]*(?:\n|\Z)')

# Only a comment outside inline code can span multiple lines
COMMENT = re.compile(r'<!--[^\n]*?-->|(?<!`)<!--.*?-->', re.DOTALL)

# "[^1]: note", or "[ref]: url" and "[ref]: url "title"", but not text such as "[Name]: some words".
# The title can continue on the next line.
DEFINITION = re.compile(
    r'\[(?:\^[^\]]*|[0-9]+)\]:|\[[^\]]+\]:(?:\s*(?:<[^<>]*>|\S+)(?:\s+["\'(](?:.*["\')]|[^"\')]*))?)?$')

# "[1] note" or "[^1] note". Directly below a line of text, this is a reference at the start of a wrapped line.
NOTE = re.compile(r'\[(?:\^[^\]]*\](?!\()|[0-9]+\](?![(\[]))')

# The underline of a title, or a horizontal rule
NOT_TEXT = re.compile(r'(?:=+|[-*_ ]+)$')

# "# Title" or a title underlined with "===" or "---"
HEADING = re.compile(
    r'^(?: {0,3}(#{1,6})(?: (.*))?|(?![>|#<]|[-*_ ]+$|[-*+] |[0-9]+[.)] )(\S.*)\n {0,3}(=+|--+) *)$', re.MULTILINE)

# "import Chart from './chart.js'" in MDX
MDX_IMPORT = re.compile(r'import (?:.* from )?(["\'])[^"\']+\1;?$')

# Consecutive lines starting with ">". The first one can come after a list marker.
QUOTE = re.compile(r'^( *(?:(?:[-*+]|[0-9]{1,9}[.)]) +)*)>.*(?:\n *>.*)*', re.MULTILINE)

LIST_MARKER = re.compile(r'(?:[-*+]|[0-9]{1,9}[.)]|#\.)(?:[ ]+|$)')
FENCE = re.compile(r'(`{3,})[^`]*$|(~{3,})')
RAW_HTML = re.compile(r'<(script|style|pre)\b', re.IGNORECASE)

# A paragraph starting with "$$", or "$...$" and "$$...$$" on one line. To not see amounts ("$5 and $10") or variables
# ("`$HOME` and `$PATH`") as math, the text can't have spaces next to the "$", and no backticks.
MATH = re.compile(
    r'^[ >*+-]*\$\$(?!\$)(?:(?!\n\n).)+?\$\$'
    r'|(?<![\\$])\$\$?(?![\s$)])[^$`\n]*(?<![\s\\])\$\$?(?![0-9A-Za-z_${])', re.DOTALL | re.MULTILINE)

# GitHub's "$`x + y`$". Other inline code is matched as well, to not see the text between "`a$`" and "`$b`" as math.
CODE_OR_MATH = re.compile(
    r'((?<!`)(`+)(?!`)(?:(?!\n\n).)+?(?<!`)\2(?!`))|(?<!\\)\$`(?!\s)[^`\n]+(?<!\s)`\$', re.DOTALL)

# Hugo shortcodes, such as "{{< figure src="a.png" >}}" or "{{% note %}}"
SHORTCODE = re.compile(r'{{[<%][^{}]*[%>]}}')

# The "[!NOTE]" of an alert
ALERT = re.compile(r'^([ >]*>[ ]*)\[![\w-]+\]', re.MULTILINE)

TASK_BOX = re.compile(r'^([ >]*(?:[-*+]|[0-9]+[.)])[ ]+)\[[ xX]\](?=\s)', re.MULTILINE)

# "1.", "1.2.", "1)" or "#." at the start of a line, possibly inside a heading, quote, list or emphasis
ENUMERATION = re.compile(r'^[ >#*+\-_~`|]*(?:(?:[0-9]+\.)+|[0-9]+\)|#\.)(?=[\s*_~`|]|$)', re.MULTILINE)

IMAGE = re.compile(r'!\[[^\]]*\](?:\([^)]*\)|\[\])')

# The "(url)", "(url "title")" or emptied label of a link
LINK_TARGET = re.compile(
    r'(?<=\])(?:\([^\s()]*(?:\([^\s()]*\)[^\s()]*)*(?:\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)|\[\])')

# A tag needs a name and attributes, so that the "<" in "a < b" is not seen as the start of one.
# Anything between angle brackets without spaces counts as well, such as <https://example.com>.
HTML_TAG = re.compile(
    r'<%.*?%>'
    r'|<![A-Za-z\[][^>]*>'
    r'|<[^<>\s]+>'
    r'|<[/?]?[A-Za-z][\w:.-]*(?:\s+[\w:@.-]+)*(?:\s*=(?:"[^"]*"|\'[^\']*\'|[^"\'<>])*|\s*[/?]?)>',
    re.DOTALL)

# Chinese characters and Japanese kana, which are written without spaces, so each counts as a word
CJK = re.compile(r'[\u3005-\u3007\u3041-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9f'
                 r'\U00020000-\U0003ffff]')


def _raw_block_end(line):
    """Return a pattern for the end of the raw block (code or script) that this line opens, if any."""
    fence = FENCE.match(line)
    if fence:
        marker = fence.group(1) or fence.group(2)
        return re.compile(r'%s{%d,}[ ]*$' % (marker[0], len(marker)))

    html = RAW_HTML.match(line)
    if html:
        end = re.compile(r'.*?(?=</%s)' % html.group(1), re.IGNORECASE)
        return None if end.match(line) else end

    return None


def _remove_code_and_definitions(text, include_code, quote_depth=0):
    """Remove code blocks (unless included), footnotes and link definitions, but keep indented text in lists.

    In quotes, only code blocks are removed, as a quoted line can start with a reference such as "[1]".
    """
    kept = []
    list_offsets = []  # Columns at which the text of the enclosing list items starts
    raw_block_end = None
    in_definition = False
    in_paragraph = False  # Indented code can't directly follow a line of text
    after_blank = True

    for line in text.split('\n'):
        content = line.strip()
        indent = len(line) - len(line.lstrip(' '))
        is_bullet = content.startswith(('-', '*'))

        if raw_block_end:
            end = raw_block_end.match(content)
            if include_code:
                # Indented, so that a "# comment" is not seen as a heading
                kept.append('    ' + line)
            elif end:
                # Text can follow a closing HTML tag
                kept.append(content[end.end():])
            if end:
                raw_block_end = None
            continue

        if not content:
            kept.append('')
            after_blank = True
            in_paragraph = False
            continue

        if in_definition and indent >= (4 if after_blank else 2) and not is_bullet:
            after_blank = False
            continue
        in_definition = False

        marker = LIST_MARKER.match(content)
        if marker or not in_paragraph:
            while list_offsets and indent < list_offsets[-1]:
                list_offsets.pop()
        after_blank = False

        base = list_offsets[-1] if list_offsets else 0
        if not in_paragraph and indent >= base + 4 and not is_bullet:
            if include_code:
                kept.append(line)
            continue

        if not quote_depth and (
                DEFINITION.match(content) or not in_paragraph and MDX_IMPORT.match(content)
                or NOTE.match(content) and (not in_paragraph or NOT_TEXT.match(kept[-1].strip()))):
            in_definition = True
            in_paragraph = False
            continue

        if marker:
            list_offsets.append(indent + len(marker.group()))
            content = content[marker.end():]

        raw_block_end = _raw_block_end(content)
        if raw_block_end:
            in_paragraph = False
            # The rest of the first line of a fenced block is not code, but its language
            # The blank line stops a "---" after the block from turning the text before it into a heading.
            kept.append(line if include_code and not FENCE.match(content) else '')
            continue

        in_paragraph = not re.match(r'#{1,6}[ ]', content)
        kept.append(line)

    def clean_quote(quote):
        prefix = quote.group(1)
        quoted = re.sub(r'^ *> ?', '', quote.group()[len(prefix):], flags=re.MULTILINE)
        quoted = _remove_code_and_definitions(quoted, include_code, quote_depth + 1)
        return prefix + '> ' + quoted.replace('\n', '\n> ')

    text = '\n'.join(kept)
    # The depth is limited because of Python's recursion limit
    return QUOTE.sub(clean_quote, text) if quote_depth < 20 else text


def _is_word(text):
    return any(char.isalnum() for char in text)


def _strip_punctuation(word):
    return word.strip(''.join(char for char in word if category(char)[0] in 'PS'))


def _empty_labels(text, original):
    """Turn "![logo]" and "[text][label]" into "![logo][]" and "[text][]" if the original has a "[logo]: url".

    Without a definition, they are not an image and a link, but could be code ("vec![1, 2]") or plain text.
    """
    def normalize(name):
        return ' '.join(name.lower().split())

    defined = {normalize(name) for name in re.findall(r'^[ >]*\[([^\[\]\n]+)\]:', original, re.MULTILINE)}
    text = re.sub(r'!\[([^\[\]\n]+)\](?![(\[])',
                  lambda image: image.group() + ('[]' if normalize(image.group(1)) in defined else ''), text)
    return re.sub(r'(?<=\])\[([^\[\]]+)\]',
                  lambda label: '[]' if normalize(label.group(1)) in defined else label.group(), text)


def _remove_blocks(markdown, include_code):
    """Remove everything that needs to be recognized before the text can be split into sections."""
    # Byte order mark, line endings and tabs
    text = markdown.lstrip('\ufeff').replace('\r\n', '\n').expandtabs(4)

    text = FRONT_MATTER.sub('', text)
    text = COMMENT.sub('', text)
    text = _empty_labels(_remove_code_and_definitions(text, include_code), text)
    text = CODE_OR_MATH.sub(r'\1', text)
    text = MATH.sub('', text)
    text = SHORTCODE.sub('', text)
    # Custom header IDs
    return re.sub(r'{#[^}\n]*}', '', text)


def _split_words(text):
    text = TASK_BOX.sub(r'\1', text)
    text = ENUMERATION.sub('', text)
    text = ALERT.sub(r'\1', text)
    text = IMAGE.sub('', text)
    # Footnote references, but not links with a number as their text or regular expressions such as `[^/]`
    text = re.sub(r'(?<!`)\[(?:\^[^\[\]\s]+|[0-9]+)\](?!\()', '', text)
    text = LINK_TARGET.sub('', text)
    # HTML tags, which can span multiple lines but not multiple paragraphs
    text = '\n\n'.join(HTML_TAG.sub('', paragraph) for paragraph in re.split(r'\n\n+', text))
    # Entities, such as "&nbsp;"
    text = unescape(text)
    text = text.replace('—', ' ')
    text = CJK.sub(r' \g<0> ', text)

    return [word for word in text.split() if _is_word(word)]


def count_words_in_markdown(markdown, include_code=False):
    return len(_split_words(_remove_blocks(markdown, include_code)))


def count_each_word(markdown, include_code=False):
    """Return a Counter of the words, in lowercase and without the punctuation around them."""
    words = _split_words(_remove_blocks(markdown, include_code))
    return Counter(_strip_punctuation(word).lower() for word in words)


def count_words_by_heading(markdown, include_code=False):
    """Return the level, title and word count of each section. Text before the first heading has level 0.

    The heading itself is included in the count, but its subsections are not.
    """
    text = _remove_blocks(markdown, include_code)
    headings = list(HEADING.finditer(text))
    starts = [heading.start() for heading in headings] + [len(text)]

    words_before = len(_split_words(text[:starts[0]]))
    sections = [(0, None, words_before)] if words_before else []
    for heading, start, end in zip(headings, starts, starts[1:]):
        marker, title, underlined_title, underline = heading.groups()
        level = len(marker) if marker else 1 if underline.startswith('=') else 2
        # Without emptied labels (but not the end of "int[][]"), and the "#" signs that can close a heading
        title = re.sub(r'(?<=[^\[]\])\[\]|(?:^| )#+ *$', '', title or underlined_title or '').strip()
        sections.append((level, title, len(_split_words(text[start:end]))))
    return sections

import re
from html import unescape

# YAML or TOML metadata at the very start of the file
FRONT_MATTER = re.compile(
    r'\A---[ ]*\n(?=[\w"\'])(?:(?:[\w"\'][^:\n]*:(?:[ ].*)?|[ #}\]-].*|)\n)*?(?:---|\.\.\.)[ ]*(?:\n|\Z)'
    r'|\A\+\+\+[ ]*\n(?:.*\n)*?\+\+\+[ ]*(?:\n|\Z)')

# Only a comment outside inline code can span multiple lines
COMMENT = re.compile(r'<!--[^\n]*?-->|(?<!`)<!--.*?-->', re.DOTALL)

# Footnote and link definitions: "[^1]: note", "[ref]: https://...", "[1] note"
DEFINITION = re.compile(r'\[(?:\^[^\]]*\](?!\()|[^\]]+\]:|[0-9]+\](?![(\[]))')

# "import Chart from './chart.js'" in MDX
MDX_IMPORT = re.compile(r'import (?:.* from )?(["\'])[^"\']+\1;?$')

LIST_MARKER = re.compile(r'(?:[-*+]|[0-9]{1,9}[.)]|#\.)(?:[ ]+|$)')
FENCE = re.compile(r'(`{3,})[^`]*$|(~{3,})')
RAW_HTML = re.compile(r'<(script|style|pre)\b', re.IGNORECASE)

# A paragraph starting with "$$", or "$...$" and "$$...$$" on one line. To not see amounts ("$5 and $10") or variables
# ("`$HOME` and `$PATH`") as math, the text can't have spaces next to the "$", and no backticks.
MATH = re.compile(
    r'^[ >*+-]*\$\$(?!\$)(?:(?!\n\n).)+?\$\$'
    r'|(?<![\\$])\$\$?(?![\s$)])[^$`\n]*(?<![\s\\])\$\$?(?![0-9A-Za-z_${])', re.DOTALL | re.MULTILINE)

# Hugo shortcodes, such as "{{< figure src="a.png" >}}" or "{{% note %}}"
SHORTCODE = re.compile(r'{{[<%][^{}]*[%>]}}')

# The "[!NOTE]" of an alert
ALERT = re.compile(r'^([ >]*>[ ]*)\[![\w-]+\]', re.MULTILINE)

TASK_BOX = re.compile(r'^([ >]*(?:[-*+]|[0-9]+[.)])[ ]+)\[[ xX]\](?=\s)', re.MULTILINE)

# "1.", "1.2.", "1)" or "#." at the start of a line, possibly inside a heading, quote, list or emphasis
ENUMERATION = re.compile(r'^[ >#*+\-_~`|]*(?:(?:[0-9]+\.)+|[0-9]+\)|#\.)(?=[\s*_~`|]|$)', re.MULTILINE)

IMAGE = re.compile(r'!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])')

# The "(url)", "(url "title")" or "[reference]" of a link
LINK_TARGET = re.compile(
    r'(?<=\])(?:\([^\s()]*(?:\([^\s()]*\)[^\s()]*)*(?:\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)|\[[^\[\]]*\])')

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
        end = re.compile(r'.*</%s' % html.group(1), re.IGNORECASE)
        return None if end.match(line) else end

    return None


def _remove_code_and_definitions(text, include_code):
    """Remove code blocks (unless included), footnotes and link definitions, but keep indented text in lists."""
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
            if include_code:
                kept.append(line)
            if raw_block_end.match(content):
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

        if DEFINITION.match(content) or (not in_paragraph and MDX_IMPORT.match(content)):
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
            if include_code and not FENCE.match(content):
                kept.append(line)
            continue

        in_paragraph = not re.match(r'#{1,6}[ ]', content)
        kept.append(line)

    return '\n'.join(kept)


def _is_word(text):
    return any(char.isalnum() for char in text)


def count_words_in_markdown(markdown, include_code=False):
    # Byte order mark, line endings and tabs
    text = markdown.lstrip('\ufeff').replace('\r\n', '\n').expandtabs(4)

    text = FRONT_MATTER.sub('', text)
    text = COMMENT.sub('', text)
    text = _remove_code_and_definitions(text, include_code)
    text = MATH.sub('', text)
    # Custom header IDs
    text = re.sub(r'{#[^}\n]*}', '', text)
    text = TASK_BOX.sub(r'\1', text)
    text = ENUMERATION.sub('', text)
    text = ALERT.sub(r'\1', text)
    text = SHORTCODE.sub('', text)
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

    return sum(_is_word(word) for word in text.split())

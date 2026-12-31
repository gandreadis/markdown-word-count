import re

# Only a comment outside inline code can span multiple lines
COMMENT = re.compile(r'<!--[^\n]*?-->|(?<!`)<!--.*?-->', re.DOTALL)

# Footnote and link definitions: "[^1]: note", "[ref]: https://...", "[1] note"
DEFINITION = re.compile(r'\[(?:\^[^\]]*\](?!\()|[^\]]+\]:|[0-9]+\](?![(\[]))')

LIST_MARKER = re.compile(r'(?:[-*+]|[0-9]{1,9}[.)]|#\.)(?:[ ]+|$)')
FENCE = re.compile(r'(`{3,})[^`]*$|(~{3,})')
RAW_HTML = re.compile(r'<(script|style|pre)\b', re.IGNORECASE)

# Linked images in reference style: "[![alt][image]][link]"
REFERENCE_BADGE = re.compile(r'\[!\[[^\]]*\]\[[^\]]*\]\](?:\[[^\]]*\]|\([^)]*\))')

# A tag needs a name and attributes, so that the "<" in "a < b" is not seen as the start of one.
# Anything between angle brackets without spaces counts as well, such as <https://example.com>.
HTML_TAG = re.compile(
    r'<%.*?%>'
    r'|<![A-Za-z\[][^>]*>'
    r'|<[^<>\s]+>'
    r'|<[/?]?[A-Za-z][\w:.-]*(?:\s+[\w:@.-]+)*(?:\s*=(?:"[^"]*"|\'[^\']*\'|[^"\'<>])*|\s*[/?]?)>',
    re.DOTALL)


def _raw_block_end(line):
    """Return a pattern for the end of the raw block (code, script or math) that this line opens, if any."""
    fence = FENCE.match(line)
    if fence:
        marker = fence.group(1) or fence.group(2)
        return re.compile(r'%s{%d,}[ ]*$' % (marker[0], len(marker)))

    html = RAW_HTML.match(line)
    if html:
        end = re.compile(r'.*</%s' % html.group(1), re.IGNORECASE)
        return None if end.match(line) else end

    if line.startswith('$$') and '$$' not in line[2:]:
        return re.compile(r'.*\$\$')

    return None


def _remove_code_and_definitions(text):
    """Remove indented code blocks, footnotes and link definitions, but keep indented text in lists."""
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
            # Only count the lines of these blocks that are not indented
            if indent < 2 or is_bullet:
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
            continue

        if DEFINITION.match(content):
            in_definition = True
            in_paragraph = False
            continue

        raw_block_end = _raw_block_end(content)
        if raw_block_end:
            in_paragraph = False
            if indent < 2:
                kept.append(line)
            continue

        if marker:
            list_offsets.append(indent + len(marker.group()))
        in_paragraph = not re.match(r'#{1,6}[ ]', content)
        kept.append(line)

    return '\n'.join(kept)


def count_words_in_markdown(markdown):
    # Line endings and tabs
    text = markdown.replace('\r\n', '\n').expandtabs(4)

    text = COMMENT.sub('', text)
    text = _remove_code_and_definitions(text)
    # Custom header IDs
    text = re.sub(r'{#[^}\n]*}', '', text)
    # Images
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    text = REFERENCE_BADGE.sub('', text)
    # HTML tags, which can span multiple lines but not multiple paragraphs
    text = '\n\n'.join(HTML_TAG.sub('', paragraph) for paragraph in re.split(r'\n\n+', text))
    # Special characters
    text = re.sub(r'[#*`~\-–^=<>+|/:]', '', text)
    # Footnote references
    text = re.sub(r'\[[0-9]*\]', '', text)
    # Enumerations
    text = re.sub(r'[0-9#]*\.', '', text)

    return len(text.split())

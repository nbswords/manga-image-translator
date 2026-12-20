"""Earlier pages of the same comic, given to LLM translators as reference.

A page is a dict mapping each source line to its translation, as MangaTranslator records them.
"""

import re
from typing import Dict, List

Page = Dict[str, str]

PAIRS_HEADER = ('Earlier pages of this comic, for reference only (source => earlier machine translation). '
                'Use them to keep names and terms consistent where they are right; they may contain mistakes, '
                'and the current Japanese takes priority. Do not translate these lines again.')

# Ollama runs Gemma with a 4096-token window by default; the prompt template, the page's own lines
# and the reply need the rest. Japanese and Chinese run at roughly one token per character.
EARLIER_PAGES_MAX_CHARS = 1200

# The page's own lines are numbered <|n|>; reference text must not carry such markers.
LINE_MARKER = re.compile(r'<\|\d+\|>')


def recent_pages(pages: List[Page], size: int) -> List[Page]:
    if size <= 0:
        return []
    pages_with_text = [page for page in pages if any(translation.strip() for translation in page.values())]
    return pages_with_text[-size:]


def format_earlier_pages(pages: List[Page]) -> str:
    """The pages' source/translation pairs, newest kept first when they exceed the character budget."""
    pairs = [pair_line(source, translation) for page in pages for source, translation in page.items()]
    kept = newest_within_budget([line for line in pairs if line], EARLIER_PAGES_MAX_CHARS - len(PAIRS_HEADER))
    if not kept:
        return ''
    return '\n'.join([PAIRS_HEADER, *kept])


def pair_line(source: str, translation: str) -> str:
    source, translation = without_line_markers(source).strip(), without_line_markers(translation).strip()
    return f'{source} => {translation}' if source and translation else ''


def without_line_markers(text: str) -> str:
    # Repeated, because removing one marker can join the text around it into another: '<|<|1|>2|>'.
    while LINE_MARKER.search(text):
        text = LINE_MARKER.sub('', text)
    return text


def newest_within_budget(lines: List[str], max_chars: int) -> List[str]:
    """The newest lines whose text, each with its preceding newline, fits in max_chars; a line too long on its own is skipped."""
    kept, used = [], 0
    for line in reversed(lines):
        if len(line) + 1 > max_chars:
            continue
        if used + len(line) + 1 > max_chars:
            break
        kept.append(line)
        used += len(line) + 1
    return kept[::-1]

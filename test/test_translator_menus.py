"""Every place that lists translators offers only those that exist, since the server refuses the others."""

import re
from pathlib import Path

import pytest

from manga_translator.config import Translator
from manga_translator.translators import TRANSLATORS
from MangaStudio_Data.app.core.constants import TRANSLATOR_GROUPS

ROOT = Path(__file__).parents[1]


def quoted_names(file, start, end):
    text = (ROOT / file).read_text(encoding='utf-8')
    return re.findall(r'"([\w-]+)"', text[text.index(start):].split(end)[0])


@pytest.mark.parametrize('offered', [
    quoted_names('server/index.html', 'validTranslators: [', ']'),
    quoted_names('front/app/types.ts', 'type TranslatorKey', ';'),
    quoted_names('front/app/types.ts', 'validTranslators', '];'),
    [name for group in TRANSLATOR_GROUPS.values() for name in group],
], ids=['server page', 'web UI type', 'web UI menu', 'Manga Studio'])
def test_menus_offer_only_translators_that_exist(offered):
    assert 'custom_openai' in offered
    for name in offered:
        assert Translator(name) in TRANSLATORS


def test_every_translator_name_has_an_implementation():
    assert set(Translator) == set(TRANSLATORS)

"""ComicRead sends no translator after it failed to reach the server; the server then uses its own default."""

import json
import re
from pathlib import Path

import pytest

import server.default_translator as default_translator
from manga_translator import Config
from manga_translator.config import Translator
from server.default_translator import read_default_translator, use_default_translator

SERVER_PAGE = Path(__file__).parent.parent / 'server' / 'index.html'


def translator_used_for(request_json):
    config = Config.parse_raw(request_json)
    use_default_translator(config)
    return config.translator.translator


@pytest.mark.parametrize('request_json, used', [
    ('{"translator": {"target_lang": "CHT"}}', Translator.custom_openai),
    ('{}', Translator.custom_openai),
    ('{"translator": {"translator": "sugoi"}}', Translator.sugoi),
    ('{"translator": {"translator_chain": "m2m100_big:ENG"}}', Translator.sugoi),
    ('{"translator": {"selective_translation": "m2m100_big:ENG"}}', Translator.sugoi),
])
def test_default_fills_in_only_when_the_request_names_no_translator(monkeypatch, request_json, used):
    monkeypatch.setattr(default_translator, 'DEFAULT_TRANSLATOR', Translator.custom_openai)
    assert translator_used_for(request_json) == used


def test_without_a_server_default_requests_stay_as_they_are(monkeypatch):
    monkeypatch.setattr(default_translator, 'DEFAULT_TRANSLATOR', None)
    assert translator_used_for('{}') == Config().translator.translator


def test_misspelt_default_is_refused_by_name_when_the_server_starts():
    with pytest.raises(ValueError, match='DEFAULT_TRANSLATOR.*custom-openai'):
        read_default_translator('custom-openai')
    assert read_default_translator('') is None


def test_first_translator_offered_to_comicread_needs_no_api_key():
    # ComicRead reads this list with this pattern and falls back to its first entry.
    text = re.search(r'(?<=validTranslators: )\[.+?\](?=,)', SERVER_PAGE.read_text(encoding='utf-8'), re.S)[0]
    offered = json.loads(re.sub(r'\s|,\s*(?=\])', '', text))
    assert offered[0] == 'custom_openai'
    assert len(offered) == len(set(offered))

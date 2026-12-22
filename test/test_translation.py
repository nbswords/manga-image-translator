import socket
from urllib.parse import urlsplit

import pytest

from manga_translator.translators import (
    TRANSLATORS,
    TranslatorChain,
    OfflineTranslator,
    MissingAPIKeyException,
    dispatch,
)
from manga_translator.translators.keys import CUSTOM_OPENAI_API_BASE, SAKURA_API_BASE

JAPANESE = ['僕はアイネと共に一度、宿の方に戻った', '改めて直面するのは部屋の問題――部屋のベッドが一つでは、さすがに狭すぎるだろう。']

def assert_translated(queries, translations):
    print(translations)
    assert len(translations) == len(queries) and all(translations)
    assert translations != queries

@pytest.mark.asyncio
async def test_text_without_words_stays_in_place_among_mixed_languages():
    queries = ['Ich bin ein deutscher', '', '目标意识']
    german, empty, chinese = await dispatch(TranslatorChain('m2m100_big:ENG'), queries)
    assert empty == ''
    assert german.isascii() and chinese.isascii() and german and chinese

@pytest.mark.asyncio
async def test_chain_hands_each_translation_to_the_next_translator():
    [translation] = await dispatch(TranslatorChain('m2m100_big:JPN;sugoi:ENG'), ['今天天气很好'])
    assert translation and translation.isascii()

@pytest.mark.asyncio
@pytest.mark.parametrize('name', ['offline', 'sugoi', 'm2m100_big'])
async def test_offline_translators(name):
    assert_translated(JAPANESE, await dispatch(TranslatorChain(f'{name}:ENG'), JAPANESE))

ONLINE_TRANSLATORS = [key.value for key, translator in TRANSLATORS.items()
                      if not issubclass(translator, OfflineTranslator) and key.value not in ('none', 'original')]
KOREAN = ['오늘 날씨가 정말 좋네요', '전철이 늦어지고 있어']
# Papago is made for Korean, and Sakura translates only into Simplified Chinese.
SAMPLES = {'papago': (KOREAN, 'CHT'), 'sakura': (JAPANESE, 'CHS')}
SELF_HOSTED = {'custom_openai': CUSTOM_OPENAI_API_BASE, 'sakura': SAKURA_API_BASE}

def is_running(api_base):
    address = urlsplit(api_base)
    try:
        socket.create_connection((address.hostname, address.port or 443), timeout=3).close()
        return True
    except OSError:
        return False

@pytest.mark.asyncio
@pytest.mark.parametrize('name', ONLINE_TRANSLATORS)
async def test_online_translators(name):
    if name in SELF_HOSTED and not is_running(SELF_HOSTED[name]):
        pytest.skip(f'No server for {name} at {SELF_HOSTED[name]}')
    if name == 'gemini_2stage':
        pytest.skip('Gemini 2-stage reads the page image, which this test does not have')
    queries, target = SAMPLES.get(name, (JAPANESE, 'ENG'))
    try:
        translations = await dispatch(TranslatorChain(f'{name}:{target}'), queries)
    except MissingAPIKeyException as e:
        pytest.skip(str(e))
    assert_translated(queries, translations)

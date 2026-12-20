"""Byte tokens that local models print instead of rare characters."""

import pytest

from manga_translator.config import TranslatorConfig
from manga_translator.translators.byte_tokens import decode_byte_tokens


@pytest.mark.parametrize('text, expected', [
    ('邊<0xE6><0x93><0xBC>邊', '邊擼邊'),
    ('<0xE6><0x93><0xBC><0xE6><0x93><0xBC>市集', '擼擼市集'),
    ('壞掉<0xE6><0x93>的', '壞掉<0xE6><0x93>的'),
    ('<0x41>', '<0x41>'),
    ('沒有', '沒有'),
])
def test_decode_byte_tokens_restores_whole_characters_only(text, expected):
    assert decode_byte_tokens(text) == expected


@pytest.mark.asyncio
async def test_custom_openai_returns_characters_instead_of_byte_tokens(make_custom_openai):
    translator, _ = make_custom_openai(['<|1|>邊<0xE6><0x93><0xBC>邊看'])
    translator.parse_args(TranslatorConfig())
    assert await translator.translate('JPN', 'CHT', ['しこしこしながら']) == ['邊擼邊看']

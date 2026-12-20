"""Server-wide settings for the custom_openai translator: thinking effort and the default prompt config."""

import json

import pytest

from manga_translator.config import TranslatorConfig


def write_prompt_config(folder, name, template):
    path = folder / name
    path.write_text(f"ollama:\n  temperature: 0.1\n  chat_system_template: '{template} {{to_lang}}'\n", encoding='utf-8')
    return str(path)


async def first_request(translator, requests, config=TranslatorConfig()):
    translator.parse_args(config)
    await translator._translate('JPN', 'CHT', ['こんにちは'])
    return json.loads(requests[0].content)


@pytest.mark.asyncio
async def test_reasoning_effort_is_sent_when_set(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'], reasoning_effort='none')
    body = await first_request(translator, requests)
    assert body['reasoning_effort'] == 'none'


@pytest.mark.asyncio
async def test_no_reasoning_effort_is_sent_by_default(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'], reasoning_effort='')
    body = await first_request(translator, requests)
    assert 'reasoning_effort' not in body


@pytest.mark.asyncio
async def test_default_prompt_config_applies_when_the_request_has_none(make_custom_openai, tmp_path):
    default = write_prompt_config(tmp_path, 'default.yaml', 'SERVER DEFAULT')
    translator, requests = make_custom_openai(['<|1|>你好'], default_gpt_config=default)
    body = await first_request(translator, requests)
    assert body['messages'][0]['content'].startswith('SERVER DEFAULT') and body['temperature'] == 0.1


@pytest.mark.asyncio
async def test_prompt_config_in_the_request_wins_over_the_default(make_custom_openai, tmp_path):
    default = write_prompt_config(tmp_path, 'default.yaml', 'SERVER DEFAULT')
    own = write_prompt_config(tmp_path, 'own.yaml', 'REQUEST OWN')
    translator, requests = make_custom_openai(['<|1|>你好'], default_gpt_config=default)
    body = await first_request(translator, requests, TranslatorConfig(gpt_config=own))
    assert body['messages'][0]['content'].startswith('REQUEST OWN')


@pytest.mark.asyncio
async def test_doujin_example_config_gives_a_traditional_chinese_prompt(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'], default_gpt_config='examples/gpt_config-doujin-cht.yaml')
    translator.parse_args(TranslatorConfig())
    await translator.translate('JPN', 'CHT', ['こんにちは'])
    body = json.loads(requests[0].content)
    assert 'Chinese (Traditional)' in body['messages'][0]['content'] and body['temperature'] == 0.1
    assert any('攝影師' in message['content'] for message in body['messages'][1:-1])

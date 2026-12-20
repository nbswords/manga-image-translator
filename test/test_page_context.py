"""Earlier-page context: choosing pages, formatting them, and handing them to translators."""

import json

import httpx
import openai
import pytest
import pytest_asyncio

import manga_translator.manga_translator as manga_translator_module
from manga_translator.config import Config
from manga_translator.manga_translator import MangaTranslator
from manga_translator.page_context import EARLIER_PAGES_MAX_CHARS, format_earlier_pages, recent_pages
from manga_translator.translators.custom_openai import CustomOpenAiTranslator
from manga_translator.utils import Context


def test_recent_pages_skips_blank_pages_and_keeps_last_n():
    pages = [{'a': 'A'}, {'b': ' '}, {'c': 'C'}, {'d': 'D'}]
    assert recent_pages(pages, 2) == [{'c': 'C'}, {'d': 'D'}]


def test_recent_pages_is_empty_when_size_is_zero():
    assert recent_pages([{'a': 'A'}], 0) == []


def test_format_earlier_pages_lists_source_and_translation():
    text = format_earlier_pages([{'たつみ先生': '辰美老师'}, {'': '', 'あ': ' '}])
    assert text.splitlines()[1:] == ['たつみ先生 => 辰美老师']


def test_format_earlier_pages_strips_line_markers():
    text = format_earlier_pages([{'<|2|>あ': '<|1|>A <|3|>B', '<|<|1|>2|>い': 'C'}])
    assert text.splitlines()[1:] == ['あ => A B', 'い => C']
    assert '<|' not in text


def test_format_earlier_pages_keeps_newest_lines_within_budget():
    pages = [{f'{page}-{line}' * 20: 'x' * 40 for line in range(15)} for page in range(3)]
    text = format_earlier_pages(pages)
    lines = text.splitlines()[1:]
    assert len(text) <= EARLIER_PAGES_MAX_CHARS
    assert lines[-1].startswith('2-14') and not lines[0].startswith('0-0')


def test_format_earlier_pages_is_empty_without_lines():
    assert format_earlier_pages([]) == ''


@pytest_asyncio.fixture
async def make_custom_openai():
    clients = []

    def make(replies):
        requests = []
        remaining = iter(replies)

        def respond(request):
            requests.append(request)
            return httpx.Response(200, json={
                'id': 'test-completion', 'object': 'chat.completion', 'created': 0, 'model': 'gemma4:e4b',
                'choices': [{'index': 0, 'finish_reason': 'stop',
                             'message': {'role': 'assistant', 'content': next(remaining)}}],
                'usage': {'prompt_tokens': 5, 'completion_tokens': 7, 'total_tokens': 12},
            })

        translator = CustomOpenAiTranslator()
        translator.client = openai.AsyncOpenAI(
            api_key='ollama', base_url='http://ollama.invalid/v1',
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        )
        clients.append(translator.client)
        return translator, requests

    yield make
    for client in clients:
        await client.close()


@pytest.mark.asyncio
async def test_custom_openai_sends_earlier_pages_before_chat_samples(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'])
    translator.set_earlier_pages('EARLIER')
    await translator._translate('JPN', 'CHS', ['こんにちは'])
    messages = json.loads(requests[0].content)['messages']
    assert messages[1] == {'role': 'system', 'content': 'EARLIER'}
    assert messages[-1]['role'] == 'user'


@pytest.mark.asyncio
async def test_custom_openai_sends_no_earlier_pages_once_cleared(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'])
    translator.set_earlier_pages('EARLIER')
    translator.set_earlier_pages('')
    await translator._translate('JPN', 'CHS', ['こんにちは'])
    messages = json.loads(requests[0].content)['messages']
    assert 'EARLIER' not in json.dumps(messages) and messages[1]['role'] != 'system'


def test_custom_openai_prompt_log_shows_earlier_pages():
    translator = CustomOpenAiTranslator()
    translator.set_earlier_pages('EARLIER')
    assert 'EARLIER' in translator._format_prompt_log('CHS', 'PROMPT')


class FakeEarlierPagesTaker:
    def __init__(self):
        self.calls = []

    def set_earlier_pages(self, text):
        self.calls.append(text)


class FakePrevContextTaker:
    def __init__(self):
        self.calls = []

    def set_prev_context(self, text=''):
        self.calls.append(text)


def make_manga_translator(context_size):
    return MangaTranslator({'context_size': context_size, 'kernel_size': 3})


def record_dispatch(monkeypatch, taker):
    """Replaces the translator dispatch, recording what the taker had been given when the page was sent."""
    seen = []

    async def fake_dispatch(chain, texts, *args):
        seen.append(list(taker.calls))
        return texts

    monkeypatch.setattr(manga_translator_module, 'dispatch_translation', fake_dispatch)
    monkeypatch.setattr(manga_translator_module, 'get_translator', lambda key: taker)
    return seen


@pytest.mark.asyncio
async def test_dispatch_gives_earlier_pages_only_for_that_page(monkeypatch):
    mt = make_manga_translator(1)
    mt.all_page_translations = [{'一': 'one'}, {'二': 'two'}]
    taker = FakeEarlierPagesTaker()
    seen = record_dispatch(monkeypatch, taker)
    config = Config(translator={'translator': 'custom_openai', 'target_lang': 'CHS'})
    await mt._dispatch_with_context(config, ['三'], Context())
    assert seen[0][-1].splitlines()[1:] == ['二 => two']
    assert taker.calls[-1] == ''


@pytest.mark.asyncio
async def test_dispatch_leaves_chained_chatgpt_without_context(monkeypatch):
    mt = make_manga_translator(3)
    mt.all_page_translations = [{'一': 'one'}]
    taker = FakePrevContextTaker()
    record_dispatch(monkeypatch, taker)
    config = Config(translator={'translator_chain': 'chatgpt:ENG'})
    await mt._dispatch_with_context(config, ['二'], Context())
    assert taker.calls == []


def test_clear_page_context_empties_memory():
    mt = make_manga_translator(3)
    mt.all_page_translations, mt._original_page_texts = [{'a': 'A'}], [{0: 'a'}]
    mt.clear_page_context()
    assert mt.all_page_translations == [] and mt._original_page_texts == []

import httpx
import openai
import pytest
import pytest_asyncio

from manga_translator.translators.custom_openai import CustomOpenAiTranslator

# https://docs.pytest.org/en/6.2.x/example/simple.html?highlight=addoption#pass-different-values-to-a-test-function-depending-on-command-line-options
def pytest_addoption(parser):
    parser.addoption('--translator', action='store', default=None, help='Chosen translator for test run')
    parser.addoption('--target-lang', action='store', default='ENG', help='Target language for translator test run')
    parser.addoption('--text', action='store', default=None, help='Text to be used for translation test run')
    parser.addoption('--count', action='store', type=int, default=1, help='Amount of times the test should be repeated')

@pytest.fixture
def translator(request):
    return request.config.getoption('--translator')

@pytest.fixture
def tgt_lang(request):
    return request.config.getoption('--target-lang')
    
@pytest.fixture
def text(request):
    return request.config.getoption('--text')

@pytest.fixture
def count(request):
    return request.config.getoption('--count')


@pytest_asyncio.fixture
async def make_custom_openai():
    clients = []

    def make(replies, **settings):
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

        translator = CustomOpenAiTranslator(**settings)
        translator.client = openai.AsyncOpenAI(
            api_key='ollama', base_url='http://ollama.invalid/v1',
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)),
        )
        clients.append(translator.client)
        return translator, requests

    yield make
    for client in clients:
        await client.close()

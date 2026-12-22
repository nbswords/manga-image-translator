import httpx
import openai
import pytest_asyncio

from manga_translator.translators.custom_openai import CustomOpenAiTranslator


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

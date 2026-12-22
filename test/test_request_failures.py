"""A request that fails inside the translator process says why in the server window."""

import logging
import pickle

import pytest
from starlette.testclient import TestClient

import manga_translator.mode.share as share


class FailingTranslator:
    def __init__(self, params):
        pass

    def add_progress_hook(self, hook):
        pass

    async def translate(self):
        raise KeyError('OPENAI_API_KEY')


@pytest.fixture
def client(monkeypatch):
    """The translator process's HTTP app, called without opening a port."""
    apps = []

    class CapturingServer:
        def __init__(self, config):
            apps.append(config.app)

        async def serve(self):
            pass

    monkeypatch.setattr(share, 'MangaTranslator', FailingTranslator)
    monkeypatch.setattr(share.uvicorn, 'Server', CapturingServer)

    import asyncio
    asyncio.run(share.MangaShare({'nonce': 'None'}).listen())
    return TestClient(apps[0])


@pytest.mark.parametrize('route, status', [('simple_execute', 500), ('execute', 200)])
def test_failed_request_logs_the_error_and_its_type(client, caplog, monkeypatch, route, status):
    monkeypatch.setattr(logging.getLogger('manga-translator'), 'propagate', True)
    response = client.post(f'/{route}/translate', content=pickle.dumps({}))
    assert response.status_code == status
    errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert errors == ["translate failed: KeyError: 'OPENAI_API_KEY'"]

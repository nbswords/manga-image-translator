"""A failed request says why in the server window, whichever of the two processes it failed in."""

import io
import logging
import pickle

import pytest
from PIL import Image
from starlette.testclient import TestClient

import manga_translator.mode.share as share
import server.myqueue as myqueue
from server.instance import ExecutorInstance, Executors
from server.main import app as web_server


def logged_errors(caplog):
    return [r.getMessage() for r in caplog.records if r.name.startswith('manga-translator') and r.levelno == logging.ERROR]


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
def test_failed_request_logs_the_error_and_its_type(client, caplog, route, status):
    response = client.post(f'/{route}/translate', content=pickle.dumps({}))
    assert response.status_code == status
    assert logged_errors(caplog) == ["translate failed: KeyError: 'OPENAI_API_KEY'"]


def upload(content):
    return TestClient(web_server).post('/translate/with-form/image', files={'image': content})


def test_web_server_logs_why_it_cannot_reach_the_translator(caplog, monkeypatch):
    executors = Executors()
    executors.register(ExecutorInstance(ip='127.0.0.1', port=9))
    monkeypatch.setattr(myqueue, 'executor_instances', executors)
    png = io.BytesIO()
    Image.new('RGB', (1, 1)).save(png, 'PNG')
    assert upload(png.getvalue()).status_code == 500
    [error] = logged_errors(caplog)
    assert 'ClientConnectorError' in error and '127.0.0.1:9' in error


def test_web_server_logs_why_it_cannot_read_an_upload(caplog):
    assert upload(b'not an image').status_code == 422
    [error] = logged_errors(caplog)
    assert 'UnidentifiedImageError' in error

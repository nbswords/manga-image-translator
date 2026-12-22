"""The server launcher warns before starting when the local model custom_openai needs is not ready."""

import json
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from launchers.check_local_model import find_problem


@contextmanager
def ollama_with(models):
    """A server that lists these installed models the way Ollama does."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            found = self.path == '/v1/models'
            self.send_response(200 if found else 404)
            self.end_headers()
            self.wfile.write(json.dumps({'data': models}).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{server.server_port}/v1'
    server.shutdown()
    server.server_close()


@pytest.fixture
def ollama():
    with ollama_with([{'id': 'gemma4:e4b'}, {'id': 'qwen:latest'}]) as address:
        yield address


@pytest.mark.parametrize('model', ['gemma4:e4b', 'qwen', ''])
def test_nothing_to_say_when_the_model_is_installed_or_none_is_set(ollama, model):
    assert find_problem(ollama, model, 'key') is None


def test_missing_model_names_the_command_that_installs_it(ollama):
    assert 'ollama pull gemma9' in find_problem(ollama, 'gemma9', 'key')


@pytest.mark.parametrize('no_models', [None, []])
def test_ollama_without_any_model_names_the_command_too(no_models):
    with ollama_with(no_models) as address:
        assert 'ollama pull gemma4:e4b' in find_problem(address, 'gemma4:e4b', 'key')


def test_unreachable_ollama_is_reported_with_its_address():
    assert 'http://127.0.0.1:9/v1' in find_problem('http://127.0.0.1:9/v1', 'gemma4:e4b', 'key')

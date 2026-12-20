"""Server side of earlier-page context: one gallery's memory at a time, and the --context-size option."""

from argparse import Namespace

import pytest
from fastapi import HTTPException
from PIL import Image
from starlette.requests import Request

import server.instance as instance_module
import server.myqueue as myqueue_module
from server.instance import ExecutorInstance, Executors
from server.main import translator_client_command
from server.myqueue import BatchQueueElement, QueueElement, TaskQueue, wait_in_queue

CLEAR_URL = 'http://127.0.0.1:5004/simple_execute/clear_page_context'
TRANSLATE_URL = 'http://127.0.0.1:5004/simple_execute/translate'
PAGE = Image.new('RGB', (1, 1))


def make_request(referer=None):
    headers = [(b'host', b'127.0.0.1:5003')]
    if referer:
        headers.append((b'referer', referer.encode()))

    async def receive():
        return {'type': 'http.request', 'body': b'', 'more_body': False}

    scope = {'type': 'http', 'method': 'POST', 'scheme': 'http', 'server': ('127.0.0.1', 5003),
             'path': '/translate/with-form/image', 'root_path': '', 'query_string': b'', 'headers': headers}
    return Request(scope, receive)


def test_gallery_is_the_referer_without_its_fragment():
    task = QueueElement(make_request('https://site/g/1/#page=3'), None, None, 0)
    assert task.gallery_key == 'https://site/g/1/'
    assert QueueElement(make_request(), None, None, 0).gallery_key is None


def test_uploads_from_the_servers_own_page_each_start_a_new_gallery():
    first = QueueElement(make_request('http://127.0.0.1:5003/'), None, None, 0)
    second = QueueElement(make_request('http://127.0.0.1:5003/'), None, None, 0)
    assert first.gallery_key != second.gallery_key


@pytest.fixture
def executor(monkeypatch):
    """One registered executor whose internal HTTP calls are recorded instead of sent."""
    calls = []

    async def fake_post(url, attributes, headers={}):
        calls.append((url, dict(headers)))

    async def fake_fetch(url, image, config=None, headers={}):
        calls.append((url, dict(headers)))
        return 'RESULT'

    monkeypatch.setattr(instance_module, 'post_attributes', fake_post)
    monkeypatch.setattr(instance_module, 'fetch_data', fake_fetch)
    executors, queue = Executors(), TaskQueue()
    monkeypatch.setattr(myqueue_module, 'executor_instances', executors)
    monkeypatch.setattr(myqueue_module, 'task_queue', queue)
    instance = ExecutorInstance(ip='127.0.0.1', port=5004, nonce='n')
    executors.register(instance)
    return instance, queue, calls


async def run_page(queue, task):
    queue.add_task(task)
    return await wait_in_queue(task, None)


@pytest.mark.asyncio
async def test_page_from_a_new_gallery_clears_memory_before_it_is_sent(executor):
    instance, queue, calls = executor
    for referer in ['https://site/g/1/', 'https://site/g/1/', None, 'https://site/g/2/']:
        assert await run_page(queue, QueueElement(make_request(referer), PAGE, None, 0)) == 'RESULT'
    assert [url for url, _ in calls] == [CLEAR_URL, TRANSLATE_URL, TRANSLATE_URL, TRANSLATE_URL,
                                         CLEAR_URL, TRANSLATE_URL]
    assert all(headers == {'X-Nonce': 'n'} for _, headers in calls)


@pytest.mark.asyncio
async def test_failed_clear_does_not_send_the_page_and_frees_the_executor(executor, monkeypatch):
    instance, queue, calls = executor
    await run_page(queue, QueueElement(make_request('https://site/g/1/'), PAGE, None, 0))
    calls.clear()

    async def failing_post(url, attributes, headers={}):
        raise HTTPException(500, 'down')

    monkeypatch.setattr(instance_module, 'post_attributes', failing_post)
    with pytest.raises(HTTPException):
        await run_page(queue, QueueElement(make_request('https://site/g/2/'), PAGE, None, 0))
    assert calls == [] and instance.gallery_key == 'https://site/g/1/' and not instance.busy


@pytest.mark.asyncio
async def test_batch_request_forgets_the_gallery(executor):
    instance, queue, calls = executor
    await run_page(queue, QueueElement(make_request('https://site/g/1/'), PAGE, None, 0))
    await run_page(queue, BatchQueueElement(make_request('https://site/g/1/'), [PAGE], None, 2))
    assert [url for url, _ in calls].count(CLEAR_URL) == 2 and instance.gallery_key is None


def test_translator_client_command_forwards_context_size():
    params = Namespace(use_gpu=True, use_gpu_limited=False, ignore_errors=False, verbose=False,
                       models_ttl=0, pre_dict=None, post_dict=None, context_size=3)
    command = translator_client_command('127.0.0.1', 5004, 'n', params)
    assert command[command.index('--context-size') + 1] == '3'
    params.context_size = 0
    assert '--context-size' not in translator_client_command('127.0.0.1', 5004, 'n', params)

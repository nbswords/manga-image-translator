import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

import pytest

from manga_translator.translators.common import InvalidServerResponse
from manga_translator.translators.papago import PapagoTranslator


@pytest.fixture
def papago(monkeypatch):
    """A stand-in for Papago's site. Tests set its answer and read the form it received."""
    class Site(BaseHTTPRequestHandler):
        answer = {}
        form = None

        def do_POST(self):
            Site.form = parse_qs(self.rfile.read(int(self.headers['Content-Length'])).decode())
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(Site.answer).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(('127.0.0.1', 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(PapagoTranslator, '_API_URL', f'http://127.0.0.1:{server.server_port}/')
    yield Site
    server.shutdown()
    server.server_close()


@pytest.mark.asyncio
async def test_lines_are_sent_together_and_come_back_apart(papago):
    papago.answer = {'translatedText': '今天天氣真好\n電車誤點了'}
    lines = ['今日はいい天気ですね', '電車が遅れている']
    assert await PapagoTranslator()._translate('ja', 'zh-TW', lines) == ['今天天氣真好', '電車誤點了']
    assert papago.form['source'] == ['ja'] and papago.form['target'] == ['zh-TW']
    assert papago.form['text'] == ['\n'.join(lines)]


@pytest.mark.asyncio
async def test_a_refusal_is_reported_with_the_answer_of_the_site(papago):
    papago.answer = {'errorCode': '60109'}
    with pytest.raises(InvalidServerResponse, match='60109'):
        await PapagoTranslator()._translate('ja', 'zh-TW', ['はい'])

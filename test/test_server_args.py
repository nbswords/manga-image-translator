"""Defaults of the web server's command line."""

import re
from pathlib import Path

from server.args import parse_arguments

WEB_UI_CONFIG = Path(__file__).parents[1] / 'front' / 'vite.config.ts'


def test_the_web_ui_looks_for_the_server_where_it_listens_by_default(monkeypatch):
    monkeypatch.setattr('sys.argv', ['main.py'])
    server = parse_arguments()
    [address] = re.findall(r'MT_SERVER_URL \?\? "(.+?)"', WEB_UI_CONFIG.read_text(encoding='utf-8'))
    assert address == f'http://{server.host}:{server.port}'

"""Defaults of the web server's command line."""

from server.args import parse_arguments


def test_server_listens_on_port_5003_by_default(monkeypatch):
    monkeypatch.setattr('sys.argv', ['main.py'])
    assert parse_arguments().port == 5003

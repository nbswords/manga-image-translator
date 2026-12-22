"""examples/Example.env lists every setting the code reads, with the code's own defaults."""

import re
import runpy
from pathlib import Path

import dotenv

ROOT = Path(__file__).parents[1]
TEMPLATE = ROOT / 'examples' / 'Example.env'
SETTING_READ = re.compile(r"""os\.(?:getenv|environ\.get)\(\s*['"](\w+)['"]""")
TEMPLATE_ENTRY = re.compile(r'^\s*#?\s*(\w+)\s*=', re.MULTILINE)
NOT_USER_SETTINGS = {'MANGA_OCR_RESULT_DIR', 'ATTN_PRECISION', 'LOCALAPPDATA', 'ProgramFiles'}


def settings_read_by_the_code():
    sources = [path for package in ('manga_translator', 'server') for path in (ROOT / package).rglob('*.py')]
    names = {name for path in sources for name in SETTING_READ.findall(path.read_text(encoding='utf-8'))}
    return names - NOT_USER_SETTINGS


def translator_keys():
    """The constants of translators/keys.py, where None and an empty string both mean "not set"."""
    module = runpy.run_path(str(ROOT / 'manga_translator' / 'translators' / 'keys.py'))
    return {name: value or '' for name, value in module.items() if name.isupper()}


def test_template_lists_every_setting():
    listed = set(TEMPLATE_ENTRY.findall(TEMPLATE.read_text(encoding='utf-8')))
    assert settings_read_by_the_code() - listed == set()


def test_copying_the_template_unchanged_keeps_every_default(monkeypatch):
    monkeypatch.setattr(dotenv, 'load_dotenv', lambda *args, **kwargs: False)
    template = dotenv.dotenv_values(TEMPLATE)
    for name in settings_read_by_the_code() | set(template):
        monkeypatch.delenv(name, raising=False)
    defaults = translator_keys()
    for name, value in template.items():
        monkeypatch.setenv(name, value)
    assert translator_keys() == defaults

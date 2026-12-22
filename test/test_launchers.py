"""The Windows launchers all start from the same Python environment."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

LAUNCHERS = Path(__file__).parents[1] / 'launchers'
SYSTEM = Path(os.environ.get('SystemRoot', '')) / 'System32'
PROBE = """@echo off
setlocal
call "%~dp0find-python.bat" || exit /b 1
echo %PROJECT_ROOT%
echo %PYTHON%
echo %PYTHONW%
"""

pytestmark = pytest.mark.skipif(sys.platform != 'win32', reason='batch files need Windows')


def add_environment(root, name, complete=True):
    scripts = root / name / 'Scripts'
    scripts.mkdir(parents=True)
    (scripts / 'python.exe').touch()
    if complete:
        (root / name / 'Lib' / 'site-packages' / 'torch').mkdir(parents=True)


def run_probe(root, answer='', path=None):
    """Calls find-python.bat as a launcher would. The search path holds Windows' own programs and this folder."""
    launchers = root / 'launchers'
    launchers.mkdir(parents=True)
    for name in ('find-python.bat', 'confirm-install.bat'):
        shutil.copy(LAUNCHERS / name, launchers)
    probe = launchers / 'probe.bat'
    probe.write_text(PROBE)
    return subprocess.run([str(probe)], input=answer, capture_output=True, text=True, errors='replace', timeout=30,
                          env={**os.environ, 'PATH': f'{path};{SYSTEM}' if path else str(SYSTEM)})


@pytest.mark.parametrize('environments, chosen', [
    (['.venv'], '.venv'), (['venv'], 'venv'), (['.venv', 'venv'], '.venv'),
])
def test_launchers_use_the_projects_environment(tmp_path, environments, chosen):
    root = tmp_path / 'my project (1)'
    for name in environments:
        add_environment(root, name)
    result = run_probe(root)
    scripts = root / chosen / 'Scripts'
    assert result.stdout.splitlines() == [str(root), str(scripts / 'python.exe'), str(scripts / 'pythonw.exe')]
    assert result.returncode == 0


@pytest.fixture
def installer(tmp_path):
    """A folder with a program named uv that fails whatever it is asked, since it is really where.exe."""
    folder = tmp_path / 'bin'
    folder.mkdir()
    shutil.copy(SYSTEM / 'where.exe', folder / 'uv.exe')
    return folder


@pytest.mark.parametrize('answer', ['', 'N'])
def test_launchers_offer_a_missing_environment_and_take_silence_as_no(tmp_path, installer, answer):
    result = run_probe(tmp_path / 'project', answer, installer)
    assert 'uv venv --python 3.12' in result.stdout and 'uv pip install --python .venv' in result.stdout
    assert 'Install it now' in result.stdout and 'installation failed' not in result.stdout
    assert result.returncode == 1


def test_launchers_try_the_installation_only_after_a_yes(tmp_path, installer):
    assert 'installation failed' in run_probe(tmp_path / 'project', 'Y', installer).stdout


def test_launchers_say_how_to_get_a_missing_installer(tmp_path):
    result = run_probe(tmp_path / 'project')
    assert 'winget install astral-sh.uv' in result.stdout and 'Install it now' not in result.stdout
    assert result.returncode == 1


def test_a_half_installed_environment_is_offered_again(tmp_path, installer):
    add_environment(tmp_path / 'project', '.venv', complete=False)
    result = run_probe(tmp_path / 'project', 'N', installer)
    assert 'Install it now' in result.stdout and result.returncode == 1

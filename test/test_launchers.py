"""The Windows launchers all start from the same Python environment."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

FIND_PYTHON = Path(__file__).parents[1] / 'launchers' / 'find-python.bat'
PROBE = """@echo off
setlocal
call "%~dp0find-python.bat" || exit /b 1
echo %PROJECT_ROOT%
echo %PYTHON%
echo %PYTHONW%
"""

pytestmark = pytest.mark.skipif(sys.platform != 'win32', reason='batch files need Windows')


def run_probe(root, *environments):
    """Calls find-python.bat as a launcher would, in a project folder holding only these environments."""
    for name in environments:
        scripts = root / name / 'Scripts'
        scripts.mkdir(parents=True)
        (scripts / 'python.exe').touch()
    launchers = root / 'launchers'
    launchers.mkdir(parents=True)
    shutil.copy(FIND_PYTHON, launchers)
    probe = launchers / 'probe.bat'
    probe.write_text(PROBE)
    return subprocess.run([str(probe)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)


@pytest.mark.parametrize('environments, chosen', [
    (['.venv'], '.venv'), (['venv'], 'venv'), (['.venv', 'venv'], '.venv'),
])
def test_launchers_use_the_projects_environment(tmp_path, environments, chosen):
    root = tmp_path / 'my project (1)'
    result = run_probe(root, *environments)
    scripts = root / chosen / 'Scripts'
    assert result.stdout.splitlines() == [str(root), str(scripts / 'python.exe'), str(scripts / 'pythonw.exe')]
    assert result.returncode == 0


def test_launchers_stop_and_say_how_to_create_a_missing_environment(tmp_path):
    result = run_probe(tmp_path / 'project')
    assert 'uv venv --python 3.12' in result.stdout and 'uv pip install' in result.stdout
    assert result.returncode == 1

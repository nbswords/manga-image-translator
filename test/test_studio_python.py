"""Which Python Manga Studio runs the translator with."""

import sys

import pytest

from MangaStudio_Data.app.core.config_loader import ConfigLoader


def python_found_in(root):
    loader = ConfigLoader.__new__(ConfigLoader)  # __init__ would load the whole translator
    loader.project_base_dir = str(root)
    return loader._find_python_executable()


def add_environment(root, name, python=('Scripts', 'python.exe')):
    executable = root.joinpath(name, *python)
    executable.parent.mkdir(parents=True)
    executable.touch()
    return str(executable)


@pytest.mark.parametrize('name', ['.venv', 'venv'])
@pytest.mark.parametrize('python', [('Scripts', 'python.exe'), ('bin', 'python')])
def test_finds_the_projects_environment(tmp_path, name, python):
    expected = add_environment(tmp_path, name, python)
    assert python_found_in(tmp_path) == expected


def test_dot_venv_wins_over_venv(tmp_path):
    add_environment(tmp_path, 'venv')
    expected = add_environment(tmp_path, '.venv')
    assert python_found_in(tmp_path) == expected


def test_falls_back_to_the_running_python(tmp_path):
    assert python_found_in(tmp_path) == sys.executable

#!/bin/bash
cd "$(dirname "$0")/.." || exit 1

find_python() {
    for python in {.venv,venv}/{bin/python,Scripts/python.exe}; do
        if [ -x "$python" ]; then
            echo "$python"
            return
        fi
    done
    echo python
}

git pull --quiet
"$(find_python)" -m manga_translator "$@"

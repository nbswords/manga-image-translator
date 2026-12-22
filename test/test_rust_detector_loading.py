"""The Rust package prints an advertisement as soon as it loads, so only the Paddle detector may load it."""
import subprocess
import sys
from pathlib import Path


def test_starting_without_the_paddle_detector_leaves_the_rust_package_unloaded():
    code = "import sys, manga_translator.detection; print('rusty_manga_image_translator' in sys.modules)"
    result = subprocess.run([sys.executable, '-c', code], cwd=Path(__file__).parents[1],
                            capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ['False']

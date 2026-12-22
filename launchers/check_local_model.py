"""Prints a warning when the local model that custom_openai needs is not ready. Never stops the launcher."""

import json
import os
import urllib.request
from typing import Optional

from dotenv import find_dotenv, load_dotenv

DEFAULT_API_BASE = 'http://localhost:11434/v1'


def installed_models(api_base: str, api_key: str) -> set[str]:
    request = urllib.request.Request(f'{api_base}/models', headers={'Authorization': f'Bearer {api_key}'})
    with urllib.request.urlopen(request, timeout=3) as response:
        return {model['id'] for model in json.load(response)['data'] or []}


def find_problem(api_base: str, model: str, api_key: str) -> Optional[str]:
    """What keeps custom_openai from translating, or None when it is ready or not set up at all."""
    if not model:
        return None
    try:
        models = installed_models(api_base.rstrip('/'), api_key)
    except (OSError, ValueError, KeyError):
        return f'No answer from {api_base}. Start Ollama, or custom_openai cannot translate.'
    if not {model, f'{model}:latest'} & models:
        return f'The model {model} is not installed. Install it with: ollama pull {model}'
    return None


if __name__ == '__main__':
    load_dotenv(find_dotenv(usecwd=True))
    problem = find_problem(os.getenv('CUSTOM_OPENAI_API_BASE') or DEFAULT_API_BASE,
                           os.getenv('CUSTOM_OPENAI_MODEL', ''),
                           os.getenv('CUSTOM_OPENAI_API_KEY') or 'ollama')
    if problem:
        print(f'WARNING: {problem}')

import os
from typing import Optional

from manga_translator import Config
from manga_translator.config import Translator

TRANSLATOR_CHOICES = {'translator', 'translator_chain', 'selective_translation'}

def read_default_translator(name: str) -> Optional[Translator]:
    if not name:
        return None
    try:
        return Translator(name)
    except ValueError as e:
        raise ValueError(f'The setting DEFAULT_TRANSLATOR names no translator: {name}') from e

DEFAULT_TRANSLATOR = read_default_translator(os.getenv('DEFAULT_TRANSLATOR', ''))

def use_default_translator(config: Config) -> None:
    """Fills in the server's default when a request names no translator, as ComicRead does after losing the server."""
    if DEFAULT_TRANSLATOR and not TRANSLATOR_CHOICES & config.translator.model_fields_set:
        config.translator.translator = DEFAULT_TRANSLATOR

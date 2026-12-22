import pytest

import manga_translator.translators.deepseek as deepseek
import manga_translator.translators.gemini_2stage as gemini_2stage
from manga_translator.translators.common import MissingAPIKeyException


@pytest.mark.parametrize('module, translator, key', [
    (deepseek, 'DeepseekTranslator', 'DEEPSEEK_API_KEY'),
    (gemini_2stage, 'Gemini2StageTranslator', 'TOGETHER_API_KEY'),
    (gemini_2stage, 'Gemini2StageTranslator', 'GEMINI_API_KEY'),
])
def test_a_missing_key_is_named(monkeypatch, module, translator, key):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    for name in ('DEEPSEEK_API_KEY', 'TOGETHER_API_KEY', 'GEMINI_API_KEY'):
        if hasattr(module, name):
            monkeypatch.setattr(module, name, '' if name == key else 'a key')
    with pytest.raises(MissingAPIKeyException, match=key):
        getattr(module, translator)()

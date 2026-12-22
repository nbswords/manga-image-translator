## Tests

### Installation

```bash
pip install pytest pytest-asyncio
```

### Usage:

Run all tests
```bash
pytest test/
```

Run specific translator test
```bash
pytest test/test_translation.py -k papago -s
```

The online translators call the real services, so an API key set in `.env` is used and may cost a little.
Services without a key, and local servers that are not running, are skipped with the reason.

To disable stdout capture add `-s --log-cli-level=DEBUG`

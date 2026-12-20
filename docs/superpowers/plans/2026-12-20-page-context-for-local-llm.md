# Earlier-page context for the local LLM translator: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the `custom_openai` translator (Gemma via Ollama) the previous pages of the same gallery as source/translation pairs, and clear that memory when ComicRead moves to another gallery.

**Architecture:** Pure helpers in a new `manga_translator/page_context.py` choose and format earlier pages. `MangaTranslator` hands the formatted text to every translator in the chain that has `set_prev_context`, and gains `clear_page_context()`. The web server reads the gallery from each request's Referer and, when it changes, calls `clear_page_context` on the translator process before sending the page; it also forwards `--context-size`.

**Tech Stack:** Python 3.12, FastAPI, aiohttp (internal calls), openai SDK, pytest + pytest-asyncio, httpx.MockTransport.

**Spec:** `docs/superpowers/specs/2026-12-20-page-context-for-local-llm-design.md`

## Global Constraints

- Behaviour of the `chatgpt` and `chatgpt_2stage` translators does not change.
- Run tests with `.venv/Scripts/python -m pytest` (never `uv run`: it would sync the venv to an empty dependency list).
- Default context size in `comicread-server.local.bat`: `--context-size 3`.
- No commits unless the user asks; leave changes in the working tree.

## Review Focus

1. A cached translator keeps the last gallery's context: `get_translator` caches instances, so the context must be set on every page, including to `""` when there is none. Test in Task 2.
2. A Referer that differs only by `#fragment` must count as the same gallery. Test in Task 3.
3. A request with no Referer (streaming path) must not clear memory. Test in Task 3.
4. A failing clear call must fail the page rather than translate with stale context. Covered by `use_gallery` raising; asserted in Task 3.
5. Context lines must not use `<|n|>` markers, so they cannot shift the numbering of the page's own lines. Test in Task 1.

---

### Task 1: Page-context helpers and context in `custom_openai`

**Files:**
- Create: `manga_translator/page_context.py`
- Modify: `manga_translator/translators/custom_openai.py` (`__init__`, `_request_translation`)
- Test: `test/test_page_context.py`

**Interfaces:**
- Produces: `recent_pages(pages: list[dict[str, str]], size: int) -> list[dict[str, str]]`; `format_source_translation_pairs(pages: list[dict[str, str]]) -> str`; `CustomOpenAiTranslator.set_prev_context(text: str = "") -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_recent_pages_skips_blank_pages_and_keeps_last_n():
    pages = [{'a': 'A'}, {'b': ' '}, {'c': 'C'}, {'d': 'D'}]
    assert recent_pages(pages, 2) == [{'c': 'C'}, {'d': 'D'}]

def test_recent_pages_is_empty_when_size_is_zero():
    assert recent_pages([{'a': 'A'}], 0) == []

def test_format_pairs_lists_source_and_translation_without_markers():
    text = format_source_translation_pairs([{'たつみ先生': '辰美老师'}, {'': '', 'あ': ' '}])
    assert text.splitlines()[1:] == ['たつみ先生 => 辰美老师']
    assert '<|' not in text

def test_format_pairs_is_empty_without_lines():
    assert format_source_translation_pairs([]) == ''

async def test_custom_openai_sends_context_before_chat_samples(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'])
    translator.set_prev_context('CONTEXT')
    await translator._translate('JPN', 'CHS', ['こんにちは'])
    messages = json.loads(requests[0].content)['messages']
    assert messages[1] == {'role': 'system', 'content': 'CONTEXT'}
    assert messages[-1]['role'] == 'user'

async def test_custom_openai_without_context_adds_no_message(make_custom_openai):
    translator, requests = make_custom_openai(['<|1|>你好'])
    await translator._translate('JPN', 'CHS', ['こんにちは'])
    messages = json.loads(requests[0].content)['messages']
    assert 'CONTEXT' not in json.dumps(messages) and messages[1]['role'] != 'system'
```

`make_custom_openai` fixture: build `CustomOpenAiTranslator()`, replace `translator.client` with `openai.AsyncOpenAI(api_key='ollama', base_url='http://ollama.invalid/v1', http_client=httpx.AsyncClient(transport=httpx.MockTransport(respond)))`, recording requests, as `test/test_api_route.py` does.

- [ ] **Step 2: Run them to see them fail**

Run: `.venv/Scripts/python -m pytest test/test_page_context.py -v`
Expected: FAIL (`ModuleNotFoundError: manga_translator.page_context`).

- [ ] **Step 3: Implement**

- `recent_pages`: pages with at least one non-blank translation, last `size` of them; `[]` when `size <= 0`.
- `format_source_translation_pairs`: `''` when no non-blank pair; otherwise the header line `Earlier pages of this comic, for reference only (source => translation). Keep names and wording consistent with them; do not translate these lines again.` followed by one `source => translation` line per pair with both sides stripped and non-blank.
- `CustomOpenAiTranslator`: `self.prev_context = ''` in `__init__`; `set_prev_context` stores `text or ''`; `_request_translation` appends `{'role': 'system', 'content': self.prev_context}` right after the main system message when non-empty.

- [ ] **Step 4: Run the tests to see them pass**

Run: `.venv/Scripts/python -m pytest test/test_page_context.py -v` → all PASS.

### Task 2: `MangaTranslator` hands context to any translator that takes it

**Files:**
- Modify: `manga_translator/manga_translator.py` (`_dispatch_with_context`, new methods next to `_build_prev_context`)
- Test: `test/test_page_context.py`

**Interfaces:**
- Consumes: Task 1 helpers.
- Produces: `MangaTranslator.clear_page_context(self) -> None` (empties `all_page_translations` and `_original_page_texts`); `MangaTranslator._share_page_context(self, chain: TranslatorChain) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_share_page_context_reaches_context_aware_translators(monkeypatch):
    mt = MangaTranslator({'context_size': 1})
    mt.all_page_translations = [{'一': 'one'}, {'二': 'two'}]
    taker, other = FakeContextTaker(), object()
    monkeypatch.setattr(manga_translator_module, 'get_translator',
                        {'custom_openai': taker, 'sugoi': other}.__getitem__)
    mt._share_page_context(TranslatorChain('custom_openai:CHS;sugoi:ENG'))
    assert taker.context.splitlines()[1:] == ['二 => two']

def test_share_page_context_resets_stale_context(monkeypatch):
    mt = MangaTranslator({'context_size': 0})
    taker = FakeContextTaker(context='OLD')
    monkeypatch.setattr(manga_translator_module, 'get_translator', lambda key: taker)
    mt._share_page_context(TranslatorChain('custom_openai:CHS'))
    assert taker.context == ''

def test_clear_page_context_empties_memory():
    mt = MangaTranslator({'context_size': 3})
    mt.all_page_translations, mt._original_page_texts = [{'a': 'A'}], [{0: 'a'}]
    mt.clear_page_context()
    assert mt.all_page_translations == [] and mt._original_page_texts == []
```

`FakeContextTaker` has `set_prev_context(text)` storing `self.context`. `TranslatorChain` keys are `Translator` enum members; the dict in the first test is keyed by their string values.

- [ ] **Step 2: Run them to see them fail** (`AttributeError: _share_page_context`).
- [ ] **Step 3: Implement.** In `_dispatch_with_context`, call `self._share_page_context(config.translator.translator_gen)` just before the generic `dispatch_translation` call; the chatgpt branch stays as it is. `_share_page_context` sets the formatted pairs of `recent_pages(self.all_page_translations, self.context_size)` on each `get_translator(key)` in `chain.translators` that has `set_prev_context`, and logs at info level how many pages it carried when that is above 0. Import `get_translator` from `.translators` so the test can patch it on the module.
- [ ] **Step 4: Run `test/test_page_context.py` and `test/test_chatgpt.py`** → all PASS.

### Task 3: Server: gallery switch and `--context-size`

**Files:**
- Modify: `server/sent_data_internal.py`, `server/instance.py`, `server/myqueue.py`, `server/args.py`, `server/main.py` (`start_translator_client_proc`), `comicread-server.local.bat`
- Test: `test/test_server_page_context.py`

**Interfaces:**
- Consumes: `MangaTranslator.clear_page_context` (Task 2), reached as `POST /simple_execute/clear_page_context`.
- Produces: `post_attributes(url: str, attributes: dict, headers: Mapping[str, str] = {}) -> Any` (body of today's `fetch_data`; `fetch_data` calls it); `gallery_key_from_referer(referer: Optional[str]) -> Optional[str]`; `QueueElement.gallery_key`; `ExecutorInstance.gallery_key: Optional[str] = None`; `ExecutorInstance.clear_page_context() -> None`; `ExecutorInstance.use_gallery(gallery_key: Optional[str]) -> None`; `translator_client_command(host: str, port: int, nonce: str, params: Namespace) -> list[str]`.

- [ ] **Step 1: Write the failing tests**

```python
def test_gallery_key_ignores_fragment_and_missing_referer():
    assert gallery_key_from_referer('https://site/g/1/#page=3') == 'https://site/g/1/'
    assert gallery_key_from_referer(None) is None and gallery_key_from_referer('') is None

async def test_use_gallery_clears_only_when_gallery_changes(monkeypatch):
    calls = []
    async def fake_post(url, attributes, headers={}):
        calls.append(url)
    monkeypatch.setattr(instance_module, 'post_attributes', fake_post)
    executor = ExecutorInstance(ip='127.0.0.1', port=5004, nonce='n')
    for key in ['A', 'A', None, 'B']:
        await executor.use_gallery(key)
    assert calls == ['http://127.0.0.1:5004/simple_execute/clear_page_context'] * 2

async def test_use_gallery_raises_when_clear_fails(monkeypatch):
    async def failing_post(url, attributes, headers={}):
        raise HTTPException(500, 'down')
    monkeypatch.setattr(instance_module, 'post_attributes', failing_post)
    executor = ExecutorInstance(ip='127.0.0.1', port=5004)
    with pytest.raises(HTTPException):
        await executor.use_gallery('A')
    assert executor.gallery_key is None

def test_translator_client_command_forwards_context_size():
    params = Namespace(use_gpu=True, use_gpu_limited=False, ignore_errors=False, verbose=False,
                       models_ttl=0, pre_dict=None, post_dict=None, context_size=3)
    command = translator_client_command('127.0.0.1', 5004, 'n', params)
    assert command[command.index('--context-size') + 1] == '3'
    params.context_size = 0
    assert '--context-size' not in translator_client_command('127.0.0.1', 5004, 'n', params)
```

- [ ] **Step 2: Run them to see them fail** (`ImportError`).
- [ ] **Step 3: Implement.**
  - `use_gallery`: does nothing for `None` or the current key; otherwise awaits `clear_page_context()` and only then stores the new key. `clear_page_context` posts `{}` with `auth_headers()`.
  - `QueueElement.__init__` sets `self.gallery_key = gallery_key_from_referer(req.headers.get('referer'))`; `BatchQueueElement` is untouched.
  - `wait_in_queue`: for a single `QueueElement`, `await instance.use_gallery(task.gallery_key)` inside the existing `try`, before `sent`/`sent_stream`, so a failure frees the executor and reports through the existing error path.
  - `server/args.py`: `--context-size`, `type=int`, `default=0`, help `Pages of earlier context given to translators that support it`.
  - `start_translator_client_proc` uses `translator_client_command`, which appends `['--context-size', str(n)]` when `n > 0`.
  - `comicread-server.local.bat`: add `--context-size 3` to the server command.
- [ ] **Step 4: Run `.venv/Scripts/python -m pytest test/test_page_context.py test/test_server_page_context.py test/test_chatgpt.py -v`** → all PASS.

### Task 4: End-to-end check

- [ ] **Step 1:** Start `comicread-server.local.bat`; wait for `GET /` to return 200.
- [ ] **Step 2:** Post three Japanese test pages to `/translate/with-form/image` with `translator: custom_openai`, `target_lang: CHS`: pages 1 and 2 with `Referer: https://example.test/g/1/`, page 3 with `Referer: https://example.test/g/2/`.
- [ ] **Step 3:** In the server log, expect the context log line carrying 1 page for page 2, and nothing carried for pages 1 and 3. All three responses are 200 `image/png`.
- [ ] **Step 4:** Stop the server.

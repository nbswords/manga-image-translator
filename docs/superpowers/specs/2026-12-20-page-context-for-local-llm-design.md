# Earlier-page context for the local LLM translator

## Intent

Gemma 4 (through Ollama and the `custom_openai` translator) translates each ComicRead page with no
idea what came before it, so names, tone and sentences that run across pages come out wrong or
inconsistent. Give it the previous few pages of the same gallery as reference.

## Constraints found

- ComicRead sends one page per request, strictly in page order, and waits for each result before
  sending the next. Each request carries only the image and the config; the non-streaming request,
  the one that works on the user's machine, also carries `Referer: <gallery page address>`. The
  streaming request carries no Referer.
- The translator process (`manga_translator shared`) is one long-lived `MangaTranslator`. It already
  keeps a page memory (`all_page_translations`, `_original_page_texts`) and builds a context string
  (`_build_prev_context`) when `context_size > 0`, but `_dispatch_with_context` only hands that
  context to the `chatgpt` and `chatgpt_2stage` translators, by name.
- The web server never passes `--context-size` to the translator process it spawns.
- The prompt must stay inside Ollama's context window on a 12 GB GPU that Gemma (9.6 GB) shares
  with the detection, OCR and inpainting models.

## Approaches

1. **Rolling context (chosen).** Each page goes to Gemma with the previous few pages of the same
   gallery. Works with ComicRead unchanged; pages still arrive one by one. Cannot see later pages.
2. **Whole chapter first.** Read every page, translate all text in one request, then render.
   Rejected: ComicRead never hands over later pages early, so it needs a modified ComicRead or a
   server that downloads the gallery itself (site-specific); nothing shows until the whole chapter
   is done; an 8B model misaligns hundreds of numbered lines; and the larger Ollama context needs
   GPU memory the other models are using.

## Design

- **Turn it on from the server.** The web server accepts `--context-size N` and passes it to the
  translator process, like `--models-ttl`. The launch script `comicread-server.local.bat` starts
  with `--context-size 1`: in a blind comparison one earlier page helped about as much as three.
- **Context reaches the translators that ask for it.** A translator that wants earlier pages as
  source/translation pairs says so by having `set_earlier_pages(text)`; today only `custom_openai`
  does. `_dispatch_with_context` gives the pairs to every such translator in the chain for that one
  dispatch, then sets them back to empty, because translators are cached and context left behind
  would reach whatever they translate next (a batch, another gallery). `custom_openai` adds the
  pairs as a system message after its main system prompt. The `chatgpt` and `chatgpt_2stage`
  translators keep their own path and context format, unchanged, also when they sit in a
  translator chain.
- **What the context says.** Each earlier line appears as `source => translation`, after one
  header line, with any `<|n|>` line markers removed so they cannot shift the numbering of the
  page's own lines. The header calls the translations earlier machine output that may contain
  mistakes, and says the current Japanese takes priority, so an early mistranslation is not
  copied forward. The earlier pages are the last N pages that had text. The whole block, header
  included, is capped at 1,200 characters, keeping the newest lines; a line too long to fit on its
  own is skipped, so it cannot push out every other line: Ollama runs Gemma with a 4,096-token window by
  default (measured: `ollama ps` shows `context_length 4096` for `gemma4:e4b`), and the prompt
  template (about 430 tokens), the page's own lines and the reply need the rest.
- **One gallery at a time.** The gallery is the request's Referer without its `#fragment`. For a
  single-page request, the server compares it with the last gallery the translator process
  remembers; when it differs, it asks the process to clear its page memory
  (`/simple_execute/clear_page_context`, with the process's `X-Nonce`) and only then sends the
  page. The first page with a Referer after the server starts always clears. If the clear fails,
  the page fails and the remembered gallery stays as it was. A request with no Referer keeps both the memory and
  the remembered gallery.
  - Uploads from the server's own web page (Referer on the server's own host) belong to no
    gallery: each one clears the memory.
  - A batch request clears the memory and forgets the gallery before it runs; if that clear
    fails, the batch fails.
- **Server-wide settings for `custom_openai`.** `CUSTOM_OPENAI_REASONING_EFFORT` is sent with every
  request as `reasoning_effort` when set; `none` turns off Gemma 4's thinking in Ollama, which made
  pages about 7 times slower in total without clearly better translations. `CUSTOM_OPENAI_GPT_CONFIG`
  names a prompt config for requests that bring none, since ComicRead sends no `gpt_config`; a
  request's own `gpt_config` still wins.
- **Rare characters arrive whole.** Gemma in Ollama prints a character it rarely uses as its UTF-8
  bytes (`<0xE6><0x93><0xBC>` for 擼). `custom_openai` turns each such run back into its characters,
  and leaves a run that does not spell whole characters as it is.
- **Internal calls are authenticated.** Every call from the web server to its translator process
  sends the nonce the process was started with, as `X-Nonce`.

## Goals

- Pages of one gallery read with consistent names and tone.
- Opening another gallery starts from clean memory.

## Non-goals

- Seeing later pages, per-gallery glossaries or character lists, or changes to ComicRead.
- Changing how the `chatgpt` translators build or use context.

## Anti-goals

- A page failing or slowing past the translator's 40 s reply timeout because the prompt grew.
- Context from one gallery showing up in another when ComicRead sends a Referer.

## Accepted limits

- If ComicRead's streaming request ever works (no Referer), the first page of a new gallery can see
  up to N pages of the previous one.
- A page ComicRead re-translates (forced retry) is added to memory again.
- The page memory keeps one translation per distinct line of a page, so a line said twice on one
  page (two different "はい") appears once, with its last translation.
- Lines retried individually after the post-translation check, and a page re-translated whole
  after a failed page-level language check, are sent without earlier pages.
- In a translator chain, every step that takes earlier pages sees the chain's final translations,
  whatever language that step itself produces.
- Pages translated by a batch request stay in memory afterwards, so a following page with no
  Referer can see them as earlier pages.

## Left to the builder

- Tests: context reaches `custom_openai`; memory clears on a Referer change and not when it is
  missing; `chatgpt` context unchanged. Then one end-to-end run through the server with two
  Japanese test pages.

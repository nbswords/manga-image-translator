# Tidying the manga-image-translator fork: design, revision 2

Date: 2026-12-22. Base: `1006f09` (upstream `d7ede06` plus 9 commits). Implemented on the branch `chore/tidy-repo`; "Added after the reorganization" at the end lists what differs from this plan.

**What changed since revision 1:** you want to keep every feature, sometimes use the desktop and web UIs, and have the
environment and functions aligned. So nothing is trimmed any more. Everything gets a clear place, and each feature is made
to start from the same Python environment, port and settings file.

## The design in short

- **One place to start things:** a new `launchers/` folder for the ComicRead server, Manga Studio, the web UI and the command line.
- **One Python environment:** every Windows launcher uses `.venv`, then `venv`, and says how to create one if neither exists.
- **One port:** 5003 everywhere in this fork.
- **One settings template:** `examples/Example.env`. Manga Studio copies it instead of keeping its own, older list.
- **A smaller root:** 40 tracked entries become 26. Only dead files and unused code are deleted.

| Launcher | Starts |
|---|---|
| `launchers\comicread-server.bat` | The translation server on port 5003, as your local `.bat` does today |
| `launchers\manga-studio.bat` | Manga Studio, with today's normal/debug menu |
| `launchers\web-ui.bat` | The web UI at `http://localhost:5173`, and the server too if it is not already running |
| `launchers\cli.bat`, `launchers/cli.sh` | The command line (today's `run.bat` and `run.sh`) |

## Target tree

```
manga-image-translator/
  launchers/          every way to start something, plus find-python.bat, which they share
  server/  manga_translator/  test/
  MangaStudio_Data/   the whole desktop app, now including MangaStudioMain.py
  front/              the whole web UI, now including its two compose files
  docker/             Dockerfile, model download script, Makefile, three compose files
  notebooks/          Colab, Kaggle
  requirements/       rocm.txt, xpu.txt, manga-studio.txt
  dict/  examples/  fonts/  docs/  training/  pip-modules/  .github/
  README.md  README_CN.md  LICENSE  pyproject.toml  setup.cfg
  requirements.txt  requirements-dev.txt  .gitignore  .gitattributes  .dockerignore
```

## What was misaligned, and what happens to it

| # | Problem | Outcome |
|---|---|---|
| 1 | Studio looks only for `venv`; this fork uses `.venv` | **Fix.** Both the launcher and `config_loader.py:26-31` look for `.venv`, then `venv` |
| 2 | PySide6 is in no requirements file | **Fix.** `requirements/manga-studio.txt` with `pyside6-essentials==6.12.1`. Studio imports only QtCore, QtGui and QtWidgets |
| 3 | Web UI calls port 8000, your server is on 5003 | **Fix.** 5003 becomes the default for both. `MT_SERVER_URL` overrides it for the web UI, `--port` for the server |
| 4 | The web UI's container setup does not work | **Leave,** and say so in `front/README.md`. It needs a build step and a new API proxy, and Docker is not running here to test them |
| 5 | Settings templates have drifted from the code | **Fix.** One template, with a test that fails when the code reads a setting it lacks |
| 6 | `uv run` uninstalls everything from `.venv` | **Fix.** `[tool.uv] managed = false` |
| 7a | `server/args.py:34` returns the wrong thing | **Remove.** Nothing in `server/` calls `dir_path` or `path` |
| 7b | `upload-cache` code after `server/main.py:293` never runs | **Leave.** `main.py:400` forces `start_instance` on, so whether that flag should mean something is a separate question |

Five more turned up during this revision:

| # | Problem | Outcome |
|---|---|---|
| 8 | The documented Docker web commands cannot start with this fork. They mount our `server/instance.py` into the upstream image, and it imports `post_attributes`, which the image does not have | **Fix.** Drop the two code mounts, so the image runs its own code |
| 9 | `.dockerignore` skips `/venv` but not `.env` or `.venv`, so building an image would copy your API keys into it | **Fix** |
| 10 | The server gives each upload from its own page a fresh start, but would treat all web UI uploads as one gallery, so one image's text would leak into the next as context | **Fix** in the web UI's proxy settings |
| 11 | `run.sh` is checked out with Windows line endings, which Bash rejects | **Fix** with `.gitattributes` |
| 12 | Studio's settings and cache files are not ignored by git, though its README says its temporary files are | **Fix** in `.gitignore` |

## Options considered

| | Do nothing | Move files only | **Move and align (chosen)** | Trim to what you run |
|---|---|---|---|---|
| Root entries | 40 | 26 | 26 | 16 |
| Every feature kept | Yes | Yes | Yes | No |
| UIs start on your machine | No | No | Yes, once their packages are installed | Removed |
| Pulling upstream | Free | Nearly free, since git follows renames | A few small conflicts, in lines both sides edit | A few `git rm` answers |
| Outcome | Rejected: fixes nothing | Rejected: UIs still broken | | Rejected by you |

## Decisions and limits

- **No decision is blocking.** Two things you may want to change later:
  - Plain `python server/main.py` now uses port 5003 instead of 8000. Only commands without `--port` notice.
  - `cli.bat` and `cli.sh` still run `git pull` before each start, as `run.*` do today.
- **Your running `comicread-server.local.bat` is not touched.** It keeps working after every commit, because `.venv` and
  `server\main.py` stay where they are.
- **Splitting `manga_translator.py`** (2,822 lines) is still a separate job, for the reasons in revision 1: upstream edits to
  moved code would have to be ported by hand, and the pipeline needs tests first.
- **Not tested here:** building or running containers. Docker is installed but its engine is not running.

## Commits

Work on a new branch from `1006f09`. Moves and behaviour changes are in separate commits. Undo in reverse order, or on their
own where nothing later depends on them.

| # | Commit | Needs | Check, besides the common ones |
|---|---|---|---|
| 1 | Point every `sakura_dict.txt` reference at `dict/` | | `git grep` finds no root path |
| 2 | Remove dead files | 1 | |
| 3 | Remove unused argument types from the server | | `server/main.py --help` output unchanged |
| 4 | Keep pytest settings in `pyproject.toml` only | | The same tests are collected |
| 5 | Move changelogs, notebooks and hardware requirements into folders | | README changelog links resolve |
| 6 | Move the Docker files into `docker/` | 1 | `docker compose config` and `make -n` succeed |
| 7 | Move the web UI's compose files into `front/` | | `docker compose config` succeeds |
| 8 | Fix line endings for shell and batch files | | `git ls-files --eol` shows `*.sh` lf, `*.bat` crlf |
| 9 | Stop `uv run` from emptying the environment | | Tried in a throwaway copy, below |
| 10 | Keep `.env` and `.venv` out of Docker images | | Reviewed by reading |
| 11 | Repair the documented Docker web commands | 6 | Compose output mounts only `result` |
| 12 | Use port 5003 as the server's default | | **Test first** |
| 13 | Point the web UI at port 5003 and separate its uploads | 12 | Proxy check, below |
| 14 | List every setting in `Example.env` | 1 | **Test first** |
| 15 | Let Studio create `.env` from `Example.env` | 14 | **Test first** |
| 16 | Let Studio find `.venv` | | **Test first** |
| 17 | Ignore the files Studio writes | | `git check-ignore` matches them, not `.gitkeep` |
| 18 | Add `launchers/` with the server and command line | 8 | **Test first** |
| 19 | Start Studio from `launchers/` | 16, 18 | Studio check, below |
| 20 | Add the web UI launcher | 13, 18 | Web UI check, below |
| 21 | Describe the launchers in both READMEs | 18-20 | Every path mentioned exists |

**Common checks, after every commit**

1. `.venv/Scripts/python -m pytest test` gives the same results as a baseline run on `1006f09`, plus the new tests.
   `test_online_translators` already fails without network services.
2. `git diff --stat 1006f09 -- server manga_translator fonts dict` lists `server/args.py` at most.
3. `examples/gpt_config-doujin-cht.yaml` is unchanged, since `.env` holds its absolute path.
4. The server's API description matches the one saved before commit 1:
   `.venv/Scripts/python -c "import json, server.main as m; print(json.dumps(m.app.openapi(), sort_keys=True))"`.

**Checks that need an install or a running program (coordinator, not implementer)**

- **Studio:** install `requirements/manga-studio.txt`, start it from the launcher, and translate one image.
- **Web UI:** run `npm ci` in `front/`, start the launcher both with and without the server running, and translate one image.
- **Proxy:** point `MT_SERVER_URL` at a small echo server and call `http://localhost:5173/api/x` with any `Referer`.
  The `Host` and the `Referer` that arrive must name the same address.
- **uv:** in a scratch folder with a copy of `pyproject.toml` and a throwaway `.venv` holding one package,
  `uv run python -c "..."` must leave that package installed. Never try this in the repository.
- **Server:** run the new launcher with `--port 5103` beside the running one, or after stopping it. Then translate one page from ComicRead.

---

# Appendix: exact changes for the implementer

Line numbers are those at `1006f09`. Never name a folder `scripts/`, `dev/`, `share/` or `lib/`: `.gitignore` would silently
ignore it. The new folder names were checked and are not ignored.

## Must not move

`.env` (found by searching upward from `manga_translator/`), `fonts/`, `models/`, `result/` (built from `BASE_PATH`,
`utils/generic.py:24-25`), `dict/` (`translators/keys.py:22,28`), `server/`, `examples/`, and `MangaStudio_Data/` itself
(`main_window.py:98` counts four folders up to find the root).

## Commits 1-4: clean up

**1.** `./sakura_dict.txt` becomes `./dict/sakura_dict.txt` in `examples/Example.env:51`,
`demo/doc/docker-compose-web-with-cpu.yml:32,41` and `demo/doc/docker-compose-web-with-gpu.yml:46`.

**2.** Delete, and remove `setup.cfg:6-7` (`per_file_ignores`, which names a missing `devscripts` file):

| File | Why it is dead |
|---|---|
| `sakura_dict.txt` | Older copy of `dict/sakura_dict.txt`, which the code uses |
| `.github/run.bat` | Changes into `.github/`, where the package cannot be found. Copy of `run.bat` |
| `devscripts/` | `make_readme.py` needs an `Auto generated end` marker that neither README has |
| `test/api_test.html` | Posts to `/colorize_translate`, which does not exist |

**3.** Delete `path` and `dir_path` from `server/args.py`. `file_path` stays; `--pre-dict` and `--post-dict` use it.

**4.** Add `pythonpath = ["."]` to `[tool.pytest.ini_options]` and delete `pytest.ini`, which has been overriding that section.
Test output becomes more verbose.

## Commits 5-7: moves only

**5.**
- `CHANGELOG*.md` to `docs/`. Update the link in `README.md:12` and `README_CN.md:12`.
- `run_as_colab.ipynb`, `run-as-kaggle.ipynb` to `notebooks/`. No edits: they clone upstream and use its port 8000.
- `requirements-rocm.txt` to `requirements/rocm.txt`, `requirements-xpu.txt` to `requirements/xpu.txt`. In both,
  `-r requirements.txt` becomes `-r ../requirements.txt`. Update the command on line 3 of the ROCm file.
- `requirements.txt` and `requirements-dev.txt` stay: CI, the Dockerfile and both READMEs use them.

**6.** `Dockerfile`, `docker_prepare.py`, `Makefile` and `demo/doc/*.yml` to `docker/`. `.dockerignore` must stay in the root.
- `Dockerfile:28`: `PYTHONPATH=/app python -u docker/docker_prepare.py`, because `PYTHONPATH` is only set at line 34.
- `.github/workflows/release.yml`: add `file: docker/Dockerfile` to the build step.
- `Makefile:3`: `docker build . -f docker/Dockerfile --tag=manga-image-translator`.
- Compose files: `./../../` becomes `./../`. The local-dev file also needs `dockerfile: docker/Dockerfile`.
- `README.md:214,246,280` and `README_CN.md:207,239,273`: `demo/doc` becomes `docker`.
- `README.md:299,305` and `README_CN.md:292,298`: `make -f docker/Makefile <target>`, run from the root.

**7.** `docker-compose.yml` and `docker-compose.debug.yml` to `front/`, with `context: .`. Add a line to both front READMEs:
the container setup does not work yet, because the image has no build step and nothing forwards `/api`. Use `npm run dev`.

## Commits 8-11: environment and Docker

**8.** New `.gitattributes`: `*.sh text eol=lf` and `*.bat text eol=crlf`. Check the shell file out again so the working copy changes.

**9.** Add `[tool.uv]` with `managed = false` to `pyproject.toml`.
- uv's settings reference: "If `false`, uv will ignore the project when `uv run` is invoked." Outside a project, `uv help run`
  says it uses the virtual environment in the current or a parent folder.
- `uv pip install` is not a project command, so the documented install should be unaffected.

**10.** Add `.env`, `.venv` and `**/node_modules` to `.dockerignore`.

**11.**
- CPU and GPU compose files: remove the `server/main.py` and `server/instance.py` mounts, keep `result`.
- `README.md:233-235,266-268` and `README_CN.md:226-228,259-261`: one mount, `-v "$(pwd)/result:/app/result"`. Today's
  `/demo/doc/../../result` is an absolute path to `/result` on the host.
- Rewrite `run-web-server` in the Makefile: Docker options first (`--gpus all -p 5003:5003 --ipc=host --rm --entrypoint python
  -v "$(CURDIR)/result:/app/result"`), then the locally built `manga-image-translator` image, then `server/main.py` and its options.
- State in the READMEs that the published image runs upstream's code, and a local build runs this fork's.

## Commits 12-17: one port, one template, one environment

**12.** Test: with only the program name in `sys.argv`, `parse_arguments().port` is 5003. It is 8000 today.
- `server/args.py:39`: default 5003, and fix the help text, which says 8080.
- `README.md:249,322,332,336,453`, `README_CN.md:242,315,325,329,446`, `front/README.md:37`, `front/README_CN.md:24`: 5003.
  The "API mode" text names 8001, but the API is on the same port as the page.
- Why 5003: the Docker commands, the `ws` and `shared` modes and your launcher already use it, and your launcher notes
  it as ComicRead's default.

**13.** `front/vite.config.ts`: `const server = process.env.MT_SERVER_URL ?? "http://127.0.0.1:5003"`. Use it as `target`, and add
`headers: { referer: server }`.
- Use `127.0.0.1`, not `localhost`: the server listens only on the IPv4 address, and Node may try IPv6 first.
- With `changeOrigin`, `Host` and `Referer` then match, so `gallery_key_for` (`server/myqueue.py`) gives each upload its own key.
- There is no JavaScript test setup, so the proxy check above covers this.

**14.** Test (`test/test_env_template.py`):
- Every name read through `os.getenv` or `os.environ.get` in `manga_translator/` and `server/` appears in `Example.env`, commented
  out or not. Allowed exceptions, which are not user settings: `MANGA_OCR_RESULT_DIR`, `ATTN_PRECISION`, `LOCALAPPDATA`, `ProgramFiles`.
- Running `keys.py` with the template's values gives the same constants as with none set, treating `None` and `''` as equal.
  Replace `dotenv.load_dotenv` with a no-op first, so the test never reads your real `.env`.

Add to `Example.env`:
- `ATLASCLOUD_API_KEY`, `_API_BASE`, `_MODEL`, `TOGETHER_API_KEY` and `TOGETHER_VL_MODEL`, with the defaults in `keys.py:43-49`.
- `CONTEXT_RETENTION = ''` and `CONTEXT_LENGTH = '20'` (Groq). An empty `CONTEXT_LENGTH` would crash `groq.py:29`.
- `WS_SECRET = ''` (WebSocket mode).
- `# MT_WEB_NONCE`, commented out only. An empty value gives the server and the translator different nonces, so calls fail.
- One line: do not share your `.env`.

Also add the `TOGETHER_*`, `CONTEXT_*` and `WS_SECRET` rows to both README tables. After commit 1, every value already in the
template equals the code's default, so copying it changes nothing.

**15.** Test: creating the file copies `Example.env` byte for byte, and never overwrites an existing `.env`.
- New `MangaStudio_Data/app/core/env_file.py` with one function, using only the standard library so the test needs no PySide6.
- `main_window.py:3044-3086`: call it, and delete the built-in list. Opening the file afterwards stays as it is.
- This also fixes Studio's `GEMINI_MODEL`, which differs from the code's default.

**16.** Test `_find_python_executable` with temporary folders: only `venv`, only `.venv`, both (`.venv` wins), neither
(`sys.executable`). Then change `config_loader.py:25-32` to loop over the two names. The module imports without PySide6.

**17.** `.gitignore`: `/MangaStudio_Data/temp/*`, `!/MangaStudio_Data/temp/.gitkeep`, `/MangaStudio_Data/studio_config.json`.

## Commits 18-21: launchers

**18.** Test (`test/test_launchers.py`, Windows only): copy `find-python.bat` into a temporary `launchers/` beside fake
environments, call it from a small probe script with no input, and check the chosen path and exit code. Cases: `.venv`, `venv`,
both, neither. In the last case the output contains the install command.

- `find-python.bat`: sets `PROJECT_ROOT`, `PYTHON` and `PYTHONW` as absolute paths. If no environment exists, it prints the two
  `uv` commands from `comicread-server.local.bat`, pauses, and returns 1.
- Every launcher starts with `setlocal`, then `call "%~dp0find-python.bat" || exit /b 1`, then `pushd "%PROJECT_ROOT%"`.
  The working directory must be the root, because Studio and the dictionary paths rely on it.
- `comicread-server.bat`: the same command and options as the local file, ending in `%*`, so a later `--port` wins.
- `run.bat` becomes `cli.bat`: keeps `git pull --quiet`, runs `"%PYTHON%" -m manga_translator %*`.
- `run.sh` becomes `cli.sh`: same search order under `bin/` and `Scripts/`, then `python`. Quote `"$@"`.
- Do not open, edit or delete the root `comicread-server.local.bat`. It is running.

**19.**
- `MangaStudioMain.py` to `MangaStudio_Data/`. Line 23 becomes `APP_SOURCE_DIR = BASE_DIR`; update the comments and the error text around it.
- `MangaStudioMainRun.bat` to `launchers/manga-studio.bat`. Keep the menu; use `%PYTHONW%` and `%PYTHON%` with
  `MangaStudio_Data\MangaStudioMain.py`. First check that PySide6 imports. If not, print
  `uv pip install -r requirements\manga-studio.txt`, because normal mode has no window to show the error in.
- New `requirements/manga-studio.txt`: `pyside6-essentials==6.12.1`. PyPI lists it for Python 3.10 to 3.15; `.venv` has 3.12.
  Pillow is already installed with the main requirements.
- `MangaStudio_Data/README.md:41-65`: new install command, paths and folder tree. It also names a
  `MangaStudioMainRun.py` that never existed.

**20.** `web-ui.bat`:
- If `front\node_modules` is missing, print `npm ci` with its folder and stop.
- Unless `MT_SERVER_URL` is set, test port 5003 with a one-line Python socket call, since `netstat` output varies by language.
  If nothing answers, `start` the server launcher in its own window.
- `call npm run dev` in `front\`. Without `call`, the script ends early, because `npm` is itself a batch file.

**21.** Both READMEs: a short "This fork" section near the top with the launcher table, `.venv`, port 5003 and the settings template.
Keep upstream's text otherwise, to limit conflicts.

## Follow-ups, not in this work

- A working container for the web UI.
- `docker/docker-compose-local-dev.yml` passes an `--image` option that does not exist and mounts an empty folder over the code.
- The compose files set some API addresses to empty text, which overrides the code's defaults.
- Studio never refreshes its cached settings schema, so new options stay hidden until `temp/schema_cache.json` is deleted.
- The `upload-cache` code in `server/main.py`, and splitting `manga_translator.py`.

---

# Added after the reorganization

These additions bring the root to 28 entries instead of 26, and also change a few files in `server/` and `manga_translator/`.

- **`start.bat`** in the root opens a menu for the launchers.
- **Missing pieces:** the launchers offer to create `.venv`, or to install PySide6 or the web UI's packages. No answer counts as no.
- **Ollama check:** `launchers/check_local_model.py` warns before the server starts when Ollama or `CUSTOM_OPENAI_MODEL` is missing. It never stops the server.
- **`.python-version`** pins 3.12. With `managed = false` alone, `uv run` keeps `.venv` but skips it when the user's own uv setting asks for another Python.
- **ComicRead errors:** failed requests print their reason, `DEFAULT_TRANSLATOR` covers requests that name none, and the page-level
  language check accepts Traditional Chinese, which langid cannot tell from Simplified.
- **Old offline translators removed:** you later decided to drop ten models released before 2026, so "every feature kept" no longer covers them.
  `offline`, `sugoi` and `m2m100_big` stay, because the defaults and the tests depend on them.
- **Papago repaired:** `test_online_translators` no longer fails as described above. Services without a key are skipped with the reason.

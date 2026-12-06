# BeeRef

BeeRef is a simple reference image viewer: a desktop app where artists drop images on an infinite canvas, arrange them, and save the board as a `.bee` file. It is a single-process Python app built on PyQt6, packaged with PyInstaller for macOS and Windows and as an AppImage for Linux.

## What we never compromise on

### 1. Simple

BeeRef is a *simple* reference viewer. Most of its appeal is that it opens fast, stays out of the way, and has no learning curve. A feature that needs a manual, a new dependency, or a new subsystem is suspect until proven otherwise.

### 2. Responsive with big boards

Boards hold hundreds of large images. Work in the scene, view, and items code runs per item, per paint, or per mouse move, so a small cost multiplies fast. Watch `paint()`, `boundingRect()`, `shape()`, and anything in a mouse or wheel event handler. Keep heavy work (decoding, exif, saving) off the paint path.

### 3. `.bee` files keep working

A `.bee` file is an SQLite database a user may have built over years. Every file saved by an older BeeRef must open in the new one, and a file must never be silently damaged. Schema changes go through `USER_VERSION` and `MIGRATIONS` in `beeref/fileio/schema.py`; see [The three ways to hurt yourself](#the-three-ways-to-hurt-yourself).

### 4. Cross-platform

BeeRef ships on Linux, macOS, and Windows and targets Python 3.15 (`requires-python` in `pyproject.toml`; `.python-version` pins the exact interpreter). Paths, shortcuts (Ctrl vs Cmd), file dialogs, clipboard formats, and HiDPI behave differently on each platform. Write code that works on all three.

## How to work here

Ambitious ideas, simple systems, software that feels obvious. Do not preserve complexity just because it already exists, and do not add machinery because it looks architecturally impressive. Understand the real constraint, then find the smallest model that makes the correct behavior unsurprising.

Measure twice, cut once, and yagni. Fight scope creep. Honor the developer's intent in a minimal, realistic way.

Treat everything below as good defaults, not hard rules. The developer's preferences override anything here. If a rule fights the task in front of you, say so loudly and get a human sign-off before breaking it.

## Terminology

- **you** = the agent reading this file. **developer** = the person you're working for. **user** = someone running BeeRef.
- **scene** (`BeeGraphicsScene`) holds the items; **view** (`BeeGraphicsView`) displays the scene and owns most user actions; **item** = anything on the canvas (pixmap, text, error placeholder); **bee file** = a saved board.

## The three ways to hurt yourself

1. **Killing by pattern.** Never `pkill -f beeref`, `pgrep | kill`, or kill a PID found by matching a name or path; the developer may have their own BeeRef open with unsaved work. Kill only a PID you captured when you started the process.
2. **Writing to the real settings.** Running BeeRef normally reads and writes the developer's real settings, keyboard shortcuts, recent files, and logs. Launch it with `--settings-dir <scratch dir>` whenever you run the app yourself. Never delete or "clean up" the default settings directory. Never save over a bee file you did not create; copy it to a scratch location first.
3. **Breaking old bee files.** Never edit `SCHEMA` in place for a shape change. Bump `USER_VERSION`, add the SQL under `MIGRATIONS[new_version]`, and test that a file at the previous version opens, migrates, and round-trips. New per-item fields go in the `data` JSON column (via `get_extra_save_data` / `create_from_data`) before reaching for a new column.

## Hit every surface

The most common defect here is a change that works on the path you tested and is missing everywhere else. Before calling work done, walk this list and say which entries applied:

- **Actions.** A user-facing command is an `Action` in `beeref/actions/actions.py` with a callback on the view, an entry in `beeref/actions/menu_structure.py`, and a default shortcut if it deserves one. Shortcuts are user-rebindable via keyboard settings, so check for clashes.
- **Undo.** Anything that changes the scene is a `QUndoCommand` in `beeref/commands.py` pushed onto the scene's undo stack, with an `undo()` that fully restores the previous state. Test redo → undo → redo.
- **Selection.** Single item, multi-selection, and no selection. Check how the change behaves with crop mode, while dragging, and with text items and error items, not just pixmaps.
- **Save / load.** If an item gains state, it must survive save → close → open, including in files from before the change.
- **Export.** Scene export (PNG/SVG) and image export may need to reflect the change.
- **Settings.** A new setting is a `FIELDS` entry in `beeref/config/settings.py` (with default and validation) plus a widget in `beeref/widgets/settings.py`, and must respect "Restore defaults".
- **Docs.** Mouse or keyboard controls are listed in `beeref/documentation/controls.html`. User-visible changes get an entry under the unreleased version in `CHANGELOG.md` (Added / Fixed / Changed, credit outside contributors by name).
- **Platforms.** See [Cross-platform](#4-cross-platform).

## Running and verifying

The project is managed with [uv](https://docs.astral.sh/uv/). `pyproject.toml` declares dependencies (runtime in `[project]`, tooling in `[dependency-groups]`), `uv.lock` pins them, `.python-version` pins the interpreter.

- `uv sync` creates `.venv` with the `dev` group. Run every tool through `uv run` (`uv run pytest`, `uv run python -m beeref`). uv re-locks and re-syncs on each `uv run`, so the environment always matches the lockfile without activating anything or calling `pip`.
- Change dependencies with `uv add <pkg>`, `uv add --dev <pkg>`, or `uv add --group <group> <pkg>`, and remove them with `uv remove`. Upgrade a single package with `uv lock --upgrade-package <pkg>` rather than re-resolving everything. `uv.lock` is uv-managed: change it only through uv, and commit it together with the `pyproject.toml` change. CI installs with `uv sync --locked`, which fails on a stale lockfile.
- Ruff formats and lints, ty type-checks, all with their default settings. Before handing back, run `uv run ruff format`, `uv run ruff check` (add `--fix` for its safe autofixes), and `uv run ty check`. ty still reports existing errors (mostly PyQt patterns such as attributes that shadow Qt methods), so CI doesn't block on it yet: make sure the code you touched adds no new diagnostics.
- Iterate on the tests you touched: `uv run pytest tests/path/test_x.py -k <name>`. Run the full suite (`uv run pytest`) before handing back if you changed shared code (scene, view, items, commands, fileio). Without a display, set `QT_QPA_PLATFORM=offscreen` or use `xvfb-run`, as CI does. Under `offscreen`, `test_mouse_press_move_window` and `test_mouse_move_movewin` in `tests/test_view.py` always fail (no real window positions); they need an X server.
- Tests use `pytest-qt` and the fixtures in `tests/conftest.py` (`main_window`, `view`, `item`, temp settings). Reuse them instead of building windows by hand, and patch dialogs rather than letting them block.
- Proof of a fix is not automatically a permanent test. Add a test when it guards behavior someone could plausibly break again; extend the existing test module for that area rather than starting a new file.
- For a user-visible change, run the app once (`uv run python -m beeref --settings-dir <scratch dir>`) and walk the flow as a user would: load images, use the feature, undo it, save, reopen. Fix anything rough before handing back. Use `--help` for debug logging options.
- App builds use `uv run pyinstaller BeeRef.spec`; the website and AppImage steps are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Pull requests

- Never make a PR or push unless the developer explicitly asks.
- Commit titles follow the repo's existing style: short, imperative, plain language (`Fix crash when dragging an image and toggling on crop mode`).
- Body: the problem in a sentence or two, then how you fixed it, then how you verified it. UI changes need before/after screenshots; upload them to the PR, never commit them.
- One request is one PR. Split only when asked.

## Plans and work artifacts

Do not commit implementation plans, research notes, scratch scripts, or test bee files you made while debugging. Keep temporary material outside the repo.

## Where code lives

- `beeref/__main__.py` - entry point and main window.
- `beeref/view.py` - `BeeGraphicsView`: action callbacks, zoom/pan, file open/save orchestration.
- `beeref/scene.py` - `BeeGraphicsScene`: items, selection, crop/edit modes, arranging.
- `beeref/items.py` - item classes, registered by `TYPE` in `item_registry`.
- `beeref/selection.py` - selection handles, multi-select, rubberband.
- `beeref/commands.py` - undo/redo commands.
- `beeref/actions/` - action definitions, menu layout, and the mixin that wires them into Qt.
- `beeref/config/` - settings, keyboard/mouse controls, command line args.
- `beeref/fileio/` - bee file SQLite I/O and migrations, image loading (exif orientation), export.
- `beeref/widgets/` - dialogs, settings UI, controls editor, welcome overlay.
- `tools/` - AppImage build scripts and Linux library lists. `BeeRef.spec` is the PyInstaller spec.

## Taste

### Modern Python

The code targets Python 3.15 only, so write current Python:

- Use `X | None`, built-in generics (`list[str]`, `dict[str, int]`), and `type Alias = ...` statements. Annotations are evaluated lazily (since 3.14), so `from __future__ import annotations` and quoted forward references are unnecessary.
- Use `match` where it reads better than an `if`/`elif` chain on a value's shape. Use comprehension unpacking (`[*row for row in grid]`) instead of `itertools.chain`.
- Startup speed is part of being [simple](#1-simple). Use `lazy import` for heavy modules that the first window doesn't need, such as export and image-metadata libraries.
- Use `frozendict` for constant module-level mappings. Use the `sentinel` builtin for a "nothing passed" default when `None` is a meaningful value.

### Type hints

Type hints exist to tell the reader something. Write them where the type is non-obvious, and leave them off where the name, the default value, or the Qt method being overridden already says it.

- Annotate public functions and methods whose parameter or return types aren't clear from context, especially anything that crosses modules: scene/view APIs, commands, fileio, settings.
- Give a dict with known keys a shape using `TypedDict`. Examples are the settings `FIELDS` entries, the per-item `data` saved to bee files, and the `menu_structure` entries. Use `closed=True` (new in 3.15) when no other keys are allowed, and `NotRequired` / `ReadOnly` where they apply. A dict whose keys are data (filename → item) stays `dict[K, V]`.
- For parameters, prefer abstract types from `collections.abc` (`Iterable`, `Sequence`, `Mapping`). For return values, prefer concrete types (`list`, `dict`). Use `object` when anything is accepted, and keep `Any` for what the type system can't express.

### Everything else

- Load bundled files with `importlib.resources`, not paths built from `__file__` (it breaks in PyInstaller builds).
- Log through `logger = logging.getLogger(__name__)`; user-facing errors go through a dialog or notification, not just the log.
- Keep Qt objects owned and parented properly; a dangling `QGraphicsItem` or a signal connected to a deleted object is a crash on another platform.
- Default to no comment. Write one only for a constraint, Qt quirk, or invariant the code can't show.

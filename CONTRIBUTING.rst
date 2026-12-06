BeeRef — Notes For Developers
=============================

BeeRef is written in Python and PyQt6.


Developing
----------

BeeRef uses `uv <https://docs.astral.sh/uv/>`_ to manage Python,
dependencies and the virtual environment. Install uv, then clone the
repository and set up the environment::

  git clone https://github.com/rbreu/beeref.git
  cd beeref
  uv sync

This installs the Python version pinned in ``.python-version`` if
needed, and installs BeeRef with all development dependencies into
``.venv``. Run commands in that environment with ``uv run``::

  uv run beeref

Run unittests with::

  uv run pytest --cov

This will also generate a coverage report:  ``htmlcov/index.html``.

Format the code with black and run the linter with::

  uv run black .
  uv run ruff check

Add or remove dependencies with ``uv add`` / ``uv remove`` (use
``--dev`` or ``--group <name>`` for development dependencies) and commit
the updated ``uv.lock`` along with ``pyproject.toml``.

Beeref files are sqlite databases, so they can be inspected with any sqlite browser.

For debugging options, run::

  uv run beeref --help


Building the app
----------------

To build the app, run::

  uv run pyinstaller BeeRef.spec

You will find the generated executable in the folder ``dist``.


Website etc.
------------

The Python version badge in the README is generated with pybadges, which
only runs on older Python versions::

  uvx --python 3.12 --from pybadges --with "setuptools<81" python -m pybadges --left-text=Python --right-text="3.15" > images/python_version_badge.svg

The `website <https://rbreu.github.io/beeref/>`_ is hosted via Github pages from the gh-pages branch. You can run it locally if you have Ruby and bundler installed::

  bundle install
  bundle exec jekyll serve --baseurl ""

import os
import shutil
import warnings
from collections.abc import Iterator
from pathlib import Path

import pytest
from sphinx.application import Sphinx
from sphinx.ext.apidoc import main as apidoc

PROJECT_ROOT = Path(__file__).parent.resolve()


@pytest.fixture(autouse=True)
def workdir(tmpdir: str) -> Iterator[Path]:
    """
    A temporary copy of the documentation, used as the current directory.

    ``docs/`` and ``src/`` is copied to ``<tmpdir>/``. file that the
    documentation includes.
    """
    path = Path(tmpdir)
    shutil.copytree(PROJECT_ROOT / "docs", path / "docs")
    shutil.copytree(PROJECT_ROOT / "src", path / "src")
    shutil.copy(PROJECT_ROOT / "LICENSE", path / "LICENSE")

    previous = Path.cwd()
    os.chdir(path)
    yield path
    os.chdir(previous)


@pytest.fixture
def sphinx_app(workdir: Path) -> Sphinx:
    """
    A built Sphinx application for the documentation.

    The API documentation is generated first, as ``make docs`` does.
    """
    apidoc(
        [
            "-o",
            f"{workdir}/docs/apidoc",
            "--force",
            "--no-toc",
            "--separate",
            "--module-first",
            f"{workdir}/src",
        ]
    )
    app = Sphinx(
        srcdir=f"{workdir}/docs",
        confdir=f"{workdir}/docs",
        outdir=f"{workdir}/build/sphinx/html",
        doctreedir=f"{workdir}/build/sphinx/doctrees",
        buildername="html",
        confoverrides={"nitpicky": True},  # -n
        freshenv=True,  # -E
        warningiserror=True,  # -W
        # keep_going=True,  # --keep-going
    )
    # The documentation is built with third-party extensions that still use
    # deprecated APIs.  This must not fail tests, which turn warnings into
    # errors.  Documentation warnings are still errors through ``-W`` above.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        warnings.simplefilter("ignore", PendingDeprecationWarning)
        app.build()

    assert app.statuscode == 0
    return app

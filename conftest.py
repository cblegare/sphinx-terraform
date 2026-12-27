import os
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace

PROJECT_ROOT = Path(__file__).parent.resolve()

EXAMPLES = sorted(
    path.name
    for path in (PROJECT_ROOT / "examples").iterdir()
    if (path / "conf.py").is_file()
)


@pytest.fixture(autouse=True)
def workdir(tmpdir: str) -> Iterator[Path]:
    """
    A temporary copy of the examples, used as the current directory.

    ``examples/`` is copied to ``<tmpdir>/examples``.
    """
    path = Path(tmpdir)
    shutil.copytree(PROJECT_ROOT / "examples", path / "examples")

    previous = Path.cwd()
    os.chdir(path)
    yield path
    os.chdir(previous)


@pytest.fixture(params=EXAMPLES)
def sphinx_app(
    workdir: Path, request: pytest.FixtureRequest
) -> Iterator[Sphinx]:
    """
    A built Sphinx application, for each example in ``examples/``.
    """
    example = workdir / "examples" / request.param
    # Sphinx registers its nodes, directives and roles globally.  Isolate each
    # application so that they do not see each other.
    with docutils_namespace():
        app = Sphinx(
            srcdir=example,
            confdir=example,
            outdir=workdir / "build" / "sphinx" / request.param,
            doctreedir=workdir / "build" / "doctrees" / request.param,
            buildername="html",
            confoverrides={"nitpicky": True},  # -n
            freshenv=True,  # -E
            warningiserror=True,  # -W
        )
        app.build()

        assert app.statuscode == 0
        yield app

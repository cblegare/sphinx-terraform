import os
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parent.resolve()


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

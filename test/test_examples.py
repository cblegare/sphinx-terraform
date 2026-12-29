"""Test that example as text creates targets as expected."""

from pathlib import Path

from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace


def sphinx_app(
    workdir: Path,
    example: str,
) -> str:
    """
    A built Sphinx example application.
    """
    assert (workdir / "examples" / example).is_dir()
    app = Sphinx(
        srcdir=workdir / "examples" / example,
        confdir=workdir / "examples" / example,
        outdir=workdir / "build" / "sphinx" / example,
        doctreedir=workdir / "build" / "doctrees" / example,
        buildername="text",
        confoverrides={"nitpicky": True},  # -n
        freshenv=True,  # -E
        warningiserror=True,  # -W
    )
    app.build()
    assert app.statuscode == 0
    filepath = workdir / "build" / "sphinx" / example / "index.txt"
    return filepath.read_text()


def test_basic_app(workdir: Path):
    with docutils_namespace():
        result = sphinx_app(workdir, "basic")
    assert (
        result
        == """\
Start with our "Nice input variable"

See the generated Terraform Definitions Index.

resource foo_resource.baz

   Some documentation written from the RestructuredText file.

   Here is a "resource".

      rm -rf /somepath

   look out "foo_data.qux"

data foo_data.qux

   Documentation for this data.

   Might be somewhat related to "foo_resource.baz".

variable some-variable

   A very nice input variable

output some-variable

   A very nice output variable
"""
    )


def test_submodule_app(workdir: Path):
    with docutils_namespace():
        result = sphinx_app(workdir, "submodule")
    assert (
        result
        == """\
The module "foobar" is declared in the root module, and the variable
"submodule/sub/submodule-input" is defined in its submodule "sub".

module foobar

variable submodule-input

   A very nice input variable in submodule

output sub_output

   A very nice output variable in submodule

data sub_data.qux

   Documentation for this data.
"""
    )


def test_markdown_app(workdir: Path):
    with docutils_namespace():
        result = sphinx_app(workdir, "markdown")
    assert (
        result
        == """\
resource foo_resource.markdown

   Here is documentation in Markdown (MyST).

   Use it like so:

      .. tf:resource:: foo_resource.markdown
          :markup: md

   Also, an hyperlink.
"""
    )


def test_auto_app(workdir: Path):
    with docutils_namespace():
        result = sphinx_app(workdir, "auto")
    assert (
        result
        == """\
variable name

   Another input, from a different file.

variable replicas

   The number of replicas.

variable zone

   The zone to deploy to.

output id

   The identifier of the thing.

output url

   Where to find it.

resource foo_server.api

   The API server.

resource foo_server.web

   The web server.

data foo_image.latest

   The latest image.

check health

   Is the service healthy?

action foo_invoke.deploy

   Deploy the service.
"""
    )

"""Test that example as text creates targets as expected."""

import io
import os
import time
from pathlib import Path

import pytest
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
"""
    )


def build_auto(workdir: Path, directive: str, buildername: str = "text") -> str:
    source = workdir / "examples" / "auto"
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: auto\n\n" + directive
    )
    with docutils_namespace():
        app = Sphinx(
            srcdir=source,
            confdir=source,
            outdir=workdir / "build" / buildername,
            doctreedir=workdir / "build" / "doctrees" / buildername,
            buildername=buildername,
            confoverrides={"nitpicky": True},
            freshenv=True,
            warningiserror=True,
        )
        app.build()
    return (workdir / "build" / buildername / "index.txt").read_text()


def variables(text: str) -> list[str]:
    return [
        line.split()[1] for line in text.splitlines() if line.startswith("var")
    ]


@pytest.mark.parametrize(
    "directive, expected",
    [
        (".. tf:autovariable::", ["internal", "name", "replicas", "zone"]),
        (".. tf:autovariable:: auto", ["internal", "name", "replicas", "zone"]),
        (
            ".. tf:autovariable::\n    :undoc-members:",
            ["internal", "name", "replicas", "undocumented", "zone"],
        ),
        (".. tf:autovariable::\n    :members: zone, name", ["name", "zone"]),
        (
            ".. tf:autovariable::\n    :members:",
            ["internal", "name", "replicas", "zone"],
        ),
        (
            ".. tf:autovariable::\n    :exclude-members: zone",
            ["internal", "name", "replicas"],
        ),
        (
            ".. tf:autovariable::\n"
            "    :members: zone, undocumented\n"
            "    :undoc-members:",
            ["undocumented", "zone"],
        ),
        (".. tf:autovariable::\n    :members: undocumented", []),
    ],
)
def test_autovariable_options(workdir: Path, directive, expected):
    assert variables(build_auto(workdir, directive)) == expected


def test_autovariable_rebuilds_when_terraform_changes(workdir: Path):
    source = workdir / "examples" / "auto"
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: auto\n\n.. tf:autovariable::\n"
    )

    def build() -> str:
        with docutils_namespace():
            app = Sphinx(
                srcdir=source,
                confdir=source,
                outdir=workdir / "build",
                doctreedir=workdir / "doctrees",
                buildername="text",
                warningiserror=True,
            )
            app.build()
        return (workdir / "build" / "index.txt").read_text()

    assert "variable added" not in build()
    tf_file = source / "auto" / "main.tf"
    tf_file.write_text(
        '# New one.\nvariable "added" {}\n' + tf_file.read_text()
    )
    os.utime(tf_file, (time.time() + 10, time.time() + 10))
    assert "variable added" in build()


@pytest.mark.parametrize("option", ["members", "exclude-members"])
def test_autovariable_unknown_member_warns(workdir: Path, option):
    source = workdir / "examples" / "auto"
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: auto\n\n"
        f".. tf:autovariable::\n    :{option}: zone, nope\n"
    )
    warnings = io.StringIO()
    with docutils_namespace():
        app = Sphinx(
            srcdir=source,
            confdir=source,
            outdir=workdir / "build",
            doctreedir=workdir / "doctrees",
            buildername="text",
            freshenv=True,
            warning=warnings,
        )
        app.build()
    assert f"Unknown variable 'nope' in the :{option}: option." in (
        warnings.getvalue()
    )

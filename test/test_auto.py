import io
import os
import time
from pathlib import Path

import pytest
from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace

from sphinxcontrib_terraform import SphinxTerraformError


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


def names(text: str, kind: str) -> list[str]:
    return [
        line.split()[1]
        for line in text.splitlines()
        if line.startswith(f"{kind} ")
    ]


def variables(text: str) -> list[str]:
    return names(text, "variable")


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


@pytest.mark.parametrize(
    "directive, expected",
    [
        (".. tf:autooutput::", ["id", "name", "url"]),
        (".. tf:autooutput:: auto", ["id", "name", "url"]),
        (".. tf:autooutput::\n    :if-not-also-variable:", ["id", "url"]),
        (
            ".. tf:autooutput::\n    :undoc-members:",
            ["id", "name", "undocumented", "url"],
        ),
        (
            ".. tf:autooutput::\n"
            "    :undoc-members:\n"
            "    :if-not-also-variable:\n"
            "    :exclude-members: id",
            ["url"],  # "undocumented" is also a variable
        ),
        (".. tf:autooutput::\n    :members: url, name", ["name", "url"]),
        (
            ".. tf:autooutput::\n    :members: url, name\n"
            "    :if-not-also-variable:",
            ["url"],
        ),
    ],
)
def test_autooutput_options(workdir: Path, directive, expected):
    assert names(build_auto(workdir, directive), "output") == expected


def test_autooutput_if_not_also_variable_counts_undocumented_variables(
    workdir: Path,
):
    (workdir / "examples" / "auto" / "auto" / "variables.tf").write_text(
        'variable "url" {}\n'
    )
    text = build_auto(workdir, ".. tf:autooutput::\n    :if-not-also-variable:")
    assert names(text, "output") == ["id"]


@pytest.mark.parametrize("option", ["members", "exclude-members"])
def test_autooutput_unknown_member_warns(workdir: Path, option):
    source = workdir / "examples" / "auto"
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: auto\n\n"
        f".. tf:autooutput::\n    :{option}: url, nope\n"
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
    assert f"Unknown output 'nope' in the :{option}: option." in (
        warnings.getvalue()
    )


def build_with_warnings(workdir: Path, directive: str) -> str:
    source = workdir / "examples" / "auto"
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: auto\n\n" + directive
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
    return warnings.getvalue()


@pytest.mark.parametrize("directive", ["autovariable", "autooutput"])
@pytest.mark.parametrize("mode", ["", " silent"])
def test_undoc_members_silent(workdir: Path, directive, mode):
    warnings = build_with_warnings(
        workdir, f".. tf:{directive}::\n    :undoc-members:{mode}\n"
    )
    assert warnings == ""


def test_undoc_members_warning(workdir: Path):
    warnings = build_with_warnings(
        workdir, ".. tf:autovariable::\n    :undoc-members: warning\n"
    )
    assert "Undocumented variable 'undocumented'." in warnings
    assert warnings.count("Undocumented variable") == 1
    assert "index.rst:3" in warnings


def test_undoc_members_warning_only_for_included_members(workdir: Path):
    warnings = build_with_warnings(
        workdir,
        ".. tf:autooutput::\n"
        "    :undoc-members: warning\n"
        "    :exclude-members: undocumented\n",
    )
    assert warnings == ""


def test_undoc_members_warning_for_outputs(workdir: Path):
    warnings = build_with_warnings(
        workdir, ".. tf:autooutput::\n    :undoc-members: warning\n"
    )
    assert "Undocumented output 'undocumented'." in warnings


def test_undoc_members_error(workdir: Path):
    with pytest.raises(SphinxTerraformError, match="Undocumented variable"):
        build_with_warnings(
            workdir, ".. tf:autovariable::\n    :undoc-members: error\n"
        )


def test_undoc_members_error_without_undocumented_members(workdir: Path):
    build_with_warnings(
        workdir,
        ".. tf:autovariable::\n"
        "    :undoc-members: error\n"
        "    :exclude-members: undocumented\n",
    )


def test_undoc_members_invalid_value(workdir: Path):
    warnings = build_with_warnings(
        workdir, ".. tf:autovariable::\n    :undoc-members: loud\n"
    )
    assert "must be one of: silent, warning, error" in warnings


@pytest.mark.parametrize(
    "kind, expected, undoc_expected",
    [
        (
            "resource",
            ["foo_server.api", "foo_server.web"],
            ["foo_disk.plain", "foo_server.api", "foo_server.web"],
        ),
        (
            "data",
            ["foo_image.latest"],
            ["foo_image.latest", "foo_image.stable"],
        ),
        ("check", ["health"], ["health", "unchecked"]),
        (
            "action",
            ["foo_invoke.deploy"],
            ["foo_invoke.deploy", "foo_invoke.unnamed"],
        ),
    ],
)
def test_auto_blocks(workdir: Path, kind, expected, undoc_expected):
    text = build_auto(workdir, f".. tf:auto{kind}::")
    assert names(text, kind) == expected
    text = build_auto(workdir, f".. tf:auto{kind}::\n    :undoc-members:")
    assert names(text, kind) == undoc_expected


def test_auto_blocks_ignore_nested_blocks(workdir: Path):
    text = build_auto(workdir, ".. tf:autodata::\n    :undoc-members:")
    assert "foo_inner" not in text


@pytest.mark.parametrize(
    "kind, member",
    [
        ("resource", "foo_server.web"),
        ("data", "foo_image.latest"),
        ("check", "health"),
        ("action", "foo_invoke.deploy"),
    ],
)
def test_auto_blocks_options(workdir: Path, kind, member):
    directive = f".. tf:auto{kind}::\n    :members: {member}\n"
    assert names(build_auto(workdir, directive), kind) == [member]
    directive = f".. tf:auto{kind}::\n    :exclude-members: {member}\n"
    assert member not in names(build_auto(workdir, directive), kind)
    directive = f".. tf:auto{kind}::\n    :members: {member}, nope\n"
    warnings = build_with_warnings(workdir, directive)
    assert f"Unknown {kind} 'nope'" in warnings


@pytest.mark.parametrize(
    "directive, expected",
    [
        (
            ".. tf:check:: health",
            "check health\n\n   Is the service healthy?\n",
        ),
        (
            ".. tf:action:: foo_invoke.deploy",
            "action foo_invoke.deploy\n\n   Deploy the service.\n",
        ),
    ],
)
def test_check_and_action_directives(workdir: Path, directive, expected):
    assert build_auto(workdir, directive) == expected


def test_check_and_action_roles(workdir: Path):
    text = build_auto(
        workdir,
        ".. tf:check:: health\n\n.. tf:action:: foo_invoke.deploy\n\n"
        "See :tf:check:`health` and :tf:action:`foo_invoke.deploy`.\n",
    )
    assert 'See "health" and "foo_invoke.deploy".' in text

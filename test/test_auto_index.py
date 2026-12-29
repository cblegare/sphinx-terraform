import io
import re
import shutil
from pathlib import Path

import pytest
from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace


def build_html(workdir: Path, rst: str) -> tuple[str, str]:
    source = workdir / "examples" / "auto"
    (source / "index.rst").write_text(".. tf:currentmodule:: auto\n\n" + rst)
    warnings = io.StringIO()
    with docutils_namespace():
        app = Sphinx(
            srcdir=source,
            confdir=source,
            outdir=workdir / "build",
            doctreedir=workdir / "doctrees",
            buildername="html",
            confoverrides={"nitpicky": True},
            freshenv=True,
            warning=warnings,
        )
        app.build()
    return (workdir / "build" / "index.html").read_text(), warnings.getvalue()


def test_autovariable_default_is_indexed_and_referenceable(workdir: Path):
    html, warnings = build_html(
        workdir, ":tf:variable:`zone`\n\n.. tf:autovariable::\n"
    )
    assert warnings == ""
    assert (
        'id="variable-auto/zone"' in html or 'id="auto/variable-zone"' in html
    )


@pytest.mark.parametrize("directive", ["autovariable", "autooutput"])
def test_auto_no_index(workdir: Path, directive):
    html, warnings = build_html(
        workdir, f".. tf:{directive}::\n    :no-index:\n"
    )
    assert warnings == ""
    assert "<dt" in html
    assert 'id="auto/' not in html
    assert 'id="variable-' not in html
    assert 'id="output-' not in html


def resolved_references(html: str) -> int:
    return len(re.findall(r'<a [^>]*><code class="xref tf', html))


def test_no_index_definitions_are_not_cross_referenceable(workdir: Path):
    html, _ = build_html(
        workdir, ":tf:variable:`zone`\n\n.. tf:autovariable::\n"
    )
    assert resolved_references(html) == 1
    html, _ = build_html(
        workdir, ":tf:variable:`zone`\n\n.. tf:autovariable::\n    :no-index:\n"
    )
    assert resolved_references(html) == 0


def test_no_index_allows_documenting_a_definition_twice(workdir: Path):
    html, warnings = build_html(
        workdir,
        ".. tf:autovariable::\n    :members: zone\n\n"
        ".. tf:variable:: zone\n    :no-index:\n",
    )
    assert warnings == ""
    assert html.count("zone") >= 2


def test_no_index_entry_keeps_the_cross_reference(workdir: Path):
    directive = ".. tf:autovariable::\n    :members: zone\n"
    build_html(workdir, directive)
    assert "zone" in (workdir / "build" / "genindex.html").read_text()

    directive += "    :no-index-entry:\n"
    build_html(workdir, directive)
    assert "zone" not in (workdir / "build" / "genindex.html").read_text()

    html, warnings = build_html(workdir, ":tf:variable:`zone`\n\n" + directive)
    assert warnings == ""
    assert resolved_references(html) == 1


@pytest.mark.parametrize("target", ["zone", "auto/zone"])
def test_xref_with_and_without_module_path(workdir: Path, target):
    html, warnings = build_html(
        workdir, f":tf:variable:`{target}`\n\n.. tf:autovariable::\n"
    )
    assert warnings == ""
    assert re.search(r'<a class="reference internal" href="#[^"]*zone"', html)


def test_xref_module_path_with_hyphen(workdir: Path):
    source = workdir / "examples" / "auto"
    conf = source / "conf.py"
    conf.write_text(conf.read_text().replace('{"auto":', '{"my-auto":'))
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: my-auto\n\n"
        ".. tf:autovariable::\n\n"
        ":tf:variable:`zone` :tf:variable:`my-auto/zone`\n"
    )
    warnings = io.StringIO()
    with docutils_namespace():
        Sphinx(
            srcdir=source,
            confdir=source,
            outdir=workdir / "build",
            doctreedir=workdir / "doctrees",
            buildername="html",
            freshenv=True,
            warning=warnings,
        ).build()
    assert warnings.getvalue() == ""


@pytest.mark.parametrize(
    "target", ["name", "output-name", "auto/name", "auto/output-name"]
)
def test_xref_name_is_not_a_substring_match(workdir: Path, target):
    # ``name`` is also the start/end of other names, and must stay unique.
    source = workdir / "examples" / "auto"
    (source / "auto" / "main.tf").write_text(
        '# A.\noutput "name" {}\n# B.\noutput "role_name" {}\n# C.\noutput "name_suffix" {}\n'
    )
    html, warnings = build_html(
        workdir, f":tf:output:`{target}`\n\n.. tf:autooutput::\n"
    )
    assert warnings == ""
    assert re.search(r'<a class="reference internal" href="#[^"]*name"', html)


@pytest.mark.parametrize(
    "target",
    [
        "foo_server.web",
        "web",
        "resource-web",
        "auto/foo_server.web",
        "auto/web",
    ],
)
def test_xref_resource_name_can_be_shortened(workdir: Path, target):
    html, warnings = build_html(
        workdir, f":tf:resource:`{target}`\n\n.. tf:autoresource::\n"
    )
    assert warnings == ""
    assert re.search(r'<a class="reference internal" href="#[^"]*web"', html)


def test_xref_prefers_current_module(workdir: Path):
    examples = workdir / "examples"
    source = examples / "auto"
    shutil.copytree(source / "auto", source / "other")
    conf = source / "conf.py"
    conf.write_text(
        conf.read_text().replace(
            '{"auto": Path(__file__).parent / "auto"}',
            '{"auto": Path(__file__).parent / "auto", '
            '"other": Path(__file__).parent / "other"}',
        )
    )
    (source / "index.rst").write_text(
        ".. tf:currentmodule:: auto\n\n.. tf:autovariable::\n\n"
        ":tf:variable:`zone`\n\n"
        ".. tf:currentmodule:: other\n\n.. tf:autovariable::\n\n"
        ":tf:variable:`zone`\n\n"
        ".. tf:currentmodule::\n\n:tf:variable:`other/zone`\n"
    )
    warnings = io.StringIO()
    with docutils_namespace():
        Sphinx(
            srcdir=source,
            confdir=source,
            outdir=workdir / "build",
            doctreedir=workdir / "doctrees",
            buildername="html",
            freshenv=True,
            warning=warnings,
        ).build()
    html = (workdir / "build" / "index.html").read_text()
    assert warnings.getvalue() == ""
    links = re.findall(
        r'<a class="reference internal" href="#([^"]*zone)"', html
    )
    assert [link.split("/")[0] for link in links] == ["auto", "other", "other"]

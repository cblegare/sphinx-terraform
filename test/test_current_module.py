"""Test that documents know the module they are in."""

import io
import re
import shutil
from pathlib import Path

from sphinx.application import Sphinx
from sphinx.util.docutils import docutils_namespace


def build(workdir: Path, pages: dict[str, str]) -> tuple[Path, str]:
    """
    Build the "auto" example as two modules, "auto" and "other".

    Args:
        workdir: The working copy of the examples.
        pages:
            The source documents by path relative to the source directory.
            The ``index`` document is written to include all the others.
    """
    source = workdir / "examples" / "auto"
    shutil.copytree(source / "auto", source / "other")
    (source / "auto" / "sub").mkdir()
    (source / "auto" / "sub" / "sub.tf").write_text(
        '# A variable of the submodule.\nvariable "sub_only" {}\n'
    )
    (source / "auto" / "docs").mkdir()
    conf = source / "conf.py"
    conf.write_text(
        conf.read_text().replace(
            '{"auto": Path(__file__).parent / "auto"}',
            '{"auto": Path(__file__).parent / "auto", '
            '"other": Path(__file__).parent / "other"}',
        )
    )
    for path, text in pages.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(text)
    toctree = "\n".join(f"   {Path(path).with_suffix('')}" for path in pages)
    (source / "index.rst").write_text(
        f"Index\n=====\n\n.. toctree::\n\n{toctree}\n"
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
    return workdir / "build", warnings.getvalue()


def links(html: str, name: str) -> list[str]:
    pattern = rf'<a class="reference internal" href="#([^"]*{name})"'
    return re.findall(pattern, html)


def variables(html: str) -> list[str]:
    return re.findall(r'id="[^"]*?/variable-([\w-]+)"', html)


def test_document_in_root_module(workdir: Path):
    out, warnings = build(
        workdir,
        {
            "auto/a.rst": "A\n=\n\n.. tf:autovariable::\n\n:tf:variable:`zone`\n",
            "other/b.rst": "B\n=\n\n.. tf:autovariable::\n\n:tf:variable:`zone`\n",
        },
    )
    assert warnings == ""
    a = (out / "auto" / "a.html").read_text()
    b = (out / "other" / "b.html").read_text()
    assert [link.split("/")[0] for link in links(a, "zone")] == ["auto"]
    assert [link.split("/")[0] for link in links(b, "zone")] == ["other"]


def test_document_in_submodule_folder(workdir: Path):
    out, warnings = build(
        workdir,
        {"auto/sub/s.rst": "S\n=\n\n.. tf:autovariable::\n"},
    )
    assert warnings == ""
    assert variables((out / "auto" / "sub" / "s.html").read_text()) == [
        "sub_only"
    ]


def test_folder_without_tf_files_is_not_a_module(workdir: Path):
    out, warnings = build(
        workdir,
        {"auto/docs/d.rst": "D\n=\n\n.. tf:autovariable::\n"},
    )
    assert warnings == ""
    html = (out / "auto" / "docs" / "d.html").read_text()
    assert "zone" in variables(html)
    assert "sub_only" not in variables(html)


def test_currentmodule_wins_over_location(workdir: Path):
    out, warnings = build(
        workdir,
        {
            "auto/a.rst": (
                ".. tf:currentmodule:: other\n\nA\n=\n\n"
                ".. tf:autovariable::\n\n:tf:variable:`zone`\n"
            )
        },
    )
    assert warnings == ""
    html = (out / "auto" / "a.html").read_text()
    assert [link.split("/")[0] for link in links(html, "zone")] == ["other"]


def test_bare_currentmodule_turns_off_detection(workdir: Path):
    _, warnings = build(
        workdir,
        {
            "auto/a.rst": (
                ".. tf:currentmodule::\n\nA\n=\n\n"
                ":tf:variable:`zone`\n\n.. tf:variable:: zone\n"
                "    :module: auto\n\n.. tf:variable:: zone\n"
                "    :module: other\n"
            )
        },
    )
    assert "Many candidates found" in warnings


def test_comment_references_are_relative_to_its_own_module(workdir: Path):
    source = workdir / "examples" / "auto"
    (source / "auto" / "extra.tf").write_text(
        '# Refers to :tf:variable:`zone`.\nvariable "extra" {}\n'
    )
    out, warnings = build(
        workdir,
        {
            "other/page.rst": (
                "P\n=\n\n.. tf:autovariable:: auto\n\n.. tf:autovariable::\n"
            )
        },
    )
    assert warnings == ""
    html = (out / "other" / "page.html").read_text()
    assert [link.split("/")[0] for link in links(html, "zone")] == [
        "auto",
        "other",
    ]

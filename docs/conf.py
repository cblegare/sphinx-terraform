import os
import sys
from datetime import datetime
from pathlib import Path

from sphinxcontrib_terraform import __version__

PROJECT_ROOT = Path(__file__).parent.parent.resolve()

sys.path.insert(0, str(PROJECT_ROOT / "docs" / "_ext"))

terraform_sources = {
    "basic": PROJECT_ROOT / "examples" / "basic" / "basic",
    "submodule": PROJECT_ROOT / "examples" / "submodule" / "submodule",
    "markdown": PROJECT_ROOT / "examples" / "markdown" / "markdown",
    "auto": PROJECT_ROOT / "examples" / "auto" / "auto",
}

author = os.getenv("SPHINX_CONF_AUTHOR", "Jonathan Feinberg")
copyright = f"{datetime.today().year}, {author}"
release = os.getenv("SPHINX_CONF_RELEASE", __version__)
project = os.getenv("SPHINX_CONF_PROJECT", "Sphinxcontrib-Terraform")
version = ".".join(release.split(".")[:2])

needs_sphinx = "7.2"
extensions = [
    "sphinx.ext.napoleon",  # Google-style docstrings
    "sphinx.ext.intersphinx",  # Link to other Sphinx docs
    "sphinx.ext.autodoc",  # Generate doc from python source
    "sphinx_autodoc_typehints",  # Read types from type annotations
    "sphinx_paramlinks",  # Link to function parameters
    "sphinx.ext.viewcode",  # Add links to highlighted source code
    "sphinx.ext.extlinks",  # Markup to shorten external links
    "sphinx_copybutton",  # «Copy» to clipboard javascript button
    "sphinx_tabs.tabs",  # Create tabbed content when building HTML.
    "sphinxcontrib_terraform",
    "sphinxcontrib_terraform.viewcode",
    "myst_parser",
]
for module_file in (PROJECT_ROOT / "docs" / "_ext").glob("[!_]*.py"):
    extensions.append(module_file.stem)

rst_prolog = f"""
.. |project| replace:: **{project}**
"""

html_theme = "pydata_sphinx_theme"
html_theme_options = {
    "icon_links": [
        {
            "name": "GitHub",
            "url": "https://github.com/jonathf/sphinxcontrib-terraform",
            "icon": "fab fa-github",
        },
    ],
    "show_prev_next": True,
    "use_edit_page_button": True,
}
html_context = {
    "github_user": "jonathf",
    "github_repo": "sphinxcontrib-terraform",
    "github_version": "main",
    "doc_path": "docs",
}
html_title = project
html_sidebars = {
    "**": [
        "search-field",
        "sidebar-nav-bs.html",
        # "localtoc.html",
        "sourcelink.html",
    ]
}
html_static_path = ["_static"]
html_css_files = [
    "style.css",
]
html_show_sourcelink = True
html_show_sphinx = True
html_show_copyright = False

copybutton_prompt_text = (
    r">>> |\.\.\. |\$ |In \[\d*\]: | {2,5}\.\.\.: | {5,8}: "
)
copybutton_prompt_is_regexp = True
copybutton_line_continuation_character = "\\"
copybutton_here_doc_delimiter = "EOT"

intersphinx_mapping = {
    "python": ("https://docs.python.org/3/", None),
    "sphinx": ("https://www.sphinx-doc.org/en/master/", None),
    "setuptools": ("https://setuptools.pypa.io/en/latest/", None),
}

nitpicky = True
nitpick_ignore = [
    ("py:class", "docutils.nodes.reference"),  # docutils has no objects.inv
    ("py:class", "pygments.lexers.configs.TerraformLexer"),  # no objects.inv
    ("py:obj", "sphinx.util.typing.OptionSpec"),  # not documented by Sphinx
    ("py:class", "sphinx.util.typing.RoleFunction"),  # not documented by Sphinx
    ("py:class", "domain label"),  # this one confuses me a lot
    ("py:exc", "sphinx.environment.NoUri"),
    ("py:class", "sphinx.highlighting.PygmentsBridge"),
    ("py:class", "sphinx.roles.XRefRole"),
    ("py:meth", "sphinx.roles.XRefRole.process_link"),
    ("py:meth", "sphinx.roles.XRefRole.result_nodes"),
    ("py:class", "docutils.nodes.Element"),
    ("py:class", "docutils.nodes.document"),
    ("py:class", "docutils.nodes.Node"),
    ("py:class", "docutils.nodes.system_message"),
]

extlinks = {
    "release": (
        "https://github.com/jonathf/sphinxcontrib-terraform/releases/tag/%s",
        "Sphinxcontrib-Terraform v%s",
    ),
    "example": (
        "https://github.com/jonathf/sphinxcontrib-terraform/tree/main/examples/%s",
        "[%s example source]",
    ),
}

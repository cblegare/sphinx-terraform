"""
Minimal configuration of the "markdown" example.

The documentation sources are in this folder.
"""

from pathlib import Path

project = "markdown"

extensions = [
    "sphinxcontrib_terraform",
    "sphinxcontrib_terraform.viewcode",
    "myst_parser",  # Markdown comments
]

terraform_sources = {"markdown": Path(__file__).parent / "markdown"}

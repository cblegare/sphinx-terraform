"""
Minimal configuration of the "auto" example.

The documentation sources are in this folder.
"""

from pathlib import Path

project = "auto"

extensions = [
    "sphinxcontrib_terraform",
    "sphinxcontrib_terraform.viewcode",
]

terraform_sources = {"auto": Path(__file__).parent / "auto"}

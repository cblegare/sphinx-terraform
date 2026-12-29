"""
Minimal configuration of the "submodule" example.

The documentation sources are in this folder.
"""

from pathlib import Path

project = "submodule"

extensions = [
    "sphinxcontrib_terraform",
    "sphinxcontrib_terraform.viewcode",
]

terraform_sources = {"submodule": Path(__file__).parent / "submodule"}

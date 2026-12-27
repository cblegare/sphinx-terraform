"""
Minimal configuration of the "basic" example.

The documentation sources are in this folder.
"""

from pathlib import Path

project = "basic"

extensions = [
    "sphinxcontrib_terraform",
    "sphinxcontrib_terraform.viewcode",
]

terraform_sources = {"basic": Path(__file__).parent / "basic"}

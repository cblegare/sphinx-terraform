"""Test finding where Terraform blocks end."""

import pytest

from sphinxcontrib_terraform import SphinxTerraformError
from sphinxcontrib_terraform.code import CodePosition
from sphinxcontrib_terraform.terraform import (
    ModuleData,
    TerraformDataSignature,
    TerraformOutputSignature,
    _top_level_line_numbers,
)


def find(code: str, signature):
    lines = code.splitlines()
    store = ModuleData.new()
    lookup = store._lookup_signature(signature, lines)
    assert lookup is not None
    return store._find_whole_definition_code(lookup, lines)


def test_one_line_block_at_end_of_file():
    _, _, body = find(
        '# Docs.\ndata "foo_a" "b" {}\n',
        TerraformDataSignature("foo", "a", "b"),
    )
    assert body.end_position == CodePosition(1, 19)


def test_one_line_block_does_not_swallow_next_block():
    code = (
        '# Docs.\ndata "foo_a" "b" {}\n\n# Out.\noutput "x" {\n  value = 1\n}\n'
    )
    _, _, body = find(code, TerraformDataSignature("foo", "a", "b"))
    assert body.end_position.line == 1
    _, _, body = find(code, TerraformOutputSignature("x"))
    assert body.end_position.line == 6


def test_multi_line_block_ignores_braces_in_strings_and_comments():
    code = (
        'output "x" {\n'
        '  value = "}"  # }\n'
        "  // }\n"
        "  /* }\n"
        "  } */\n"
        '  other = "${var.a}"\n'
        "}\n"
        'output "y" {}\n'
    )
    _, _, body = find(code, TerraformOutputSignature("x"))
    assert body.end_position == CodePosition(6, 1)


def test_unclosed_block():
    with pytest.raises(SphinxTerraformError):
        find('output "x" {\n', TerraformOutputSignature("x"))


MULTILINE_INTERPOLATION = """\
# Docs.
variable "steps" {
  validation {
    error_message = "bad: ${jsonencode([
      for step in var.steps : step if !contains(["a", "b"], step)
    ])}"
  }
}

# More docs.
variable "after" {}
"""

HEREDOC = """\
# Docs.
variable "policy" {
  default = <<-EOT
    { "unbalanced": "}}}
  EOT
}

# More docs.
variable "after" {}
"""


@pytest.mark.parametrize("code", [MULTILINE_INTERPOLATION, HEREDOC])
def test_block_with_multiline_string_does_not_hide_later_blocks(code: str):
    lines = code.splitlines()
    top_level = [
        lines[number]
        for number in _top_level_line_numbers(lines)
        if lines[number].startswith("variable")
    ]
    assert top_level[-1] == 'variable "after" {}'
    assert len(top_level) == 2

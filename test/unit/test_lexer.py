"""Test the Terraform lexer."""

from pygments.token import Error

from sphinxcontrib_terraform.viewcode.lexer import HclLexer

CODE = """\
check "health" {
  data "foo_a" "b" {}

  assert {
    condition     = true
    error_message = "Unhealthy."
  }
}

action "foo_invoke" "deploy" {}
resource "foo_a" "b" {}
"""


def test_lexer_knows_check_and_action():
    tokens = list(HclLexer().get_tokens(CODE))
    assert [value for kind, value in tokens if kind is Error] == []

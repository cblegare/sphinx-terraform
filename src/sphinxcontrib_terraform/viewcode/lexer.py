"""
A Pygments lexer that knows the newer Terraform block types.

The Pygments Terraform lexer only highlights the block types it knows. Others,
like ``check "name" {``, are lexed as errors, which makes Sphinx warn and skip
the highlighting of the whole file.
"""

from pygments.lexer import bygroups, inherit
from pygments.lexers.configs import TerraformLexer
from pygments.token import Keyword, Name, Punctuation, Whitespace

LEXER_ALIAS = "sphinxcontrib-terraform"
"""
The name the lexer is registered under.
"""

EXTRA_BLOCK_TYPES = ("action", "check")
"""
Block types missing from the Pygments lexer.
"""


class HclLexer(TerraformLexer):
    """
    The Pygments Terraform lexer, extended with more block types.
    """

    name = "Terraform (sphinxcontrib-terraform)"
    aliases = [LEXER_ALIAS]
    filenames: list[str] = []
    mimetypes: list[str] = []

    tokens = {
        "basic": [
            # e.g. check "some-name" {
            # e.g. action "some_type" "some-name" {
            (
                rf"\b({'|'.join(EXTRA_BLOCK_TYPES)})"
                r'(\s+)("[0-9a-zA-Z-_]+")?(\s*)("[0-9a-zA-Z-_]+")(\s+)(\{)',
                bygroups(
                    Keyword.Reserved,
                    Whitespace,
                    Name.Class,
                    Whitespace,
                    Name.Variable,
                    Whitespace,
                    Punctuation,
                ),
            ),
            inherit,
        ],
    }

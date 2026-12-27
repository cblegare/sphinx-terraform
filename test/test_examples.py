from sphinx.application import Sphinx


def test_examples(sphinx_app: Sphinx):
    assert sphinx_app.statuscode == 0

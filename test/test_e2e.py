from sphinx.application import Sphinx


def test_e2e(sphinx_app: Sphinx):
    assert sphinx_app.statuscode == 0

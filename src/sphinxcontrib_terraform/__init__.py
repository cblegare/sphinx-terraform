"""
This is **not** an API.
"""

from pathlib import Path

from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.environment import BuildEnvironment
from sphinx.errors import SphinxError
from sphinx.highlighting import PygmentsBridge
from sphinx.util.logging import getLogger

from sphinxcontrib_terraform.i18n import t__
from sphinxcontrib_terraform.sphinxapi import ExtensionMetadata

# The version is written in a file so that it is available both to the build
# and to the code, whether the package is installed or not.
__version__ = Path(__file__).with_name("VERSION").read_text().strip()


log = getLogger(__name__)


DOMAIN_NAME = "tf"


class SphinxTerraformError(SphinxError):
    category = "Sphinxcontrib-Terraform error"


def setup(app: Sphinx) -> ExtensionMetadata:
    app.require_sphinx("7.0")

    app.add_config_value("terraform_sources", app.srcdir, "env", [str, dict])
    app.add_config_value("terraform_comment_markup", "", "env", [str])
    from sphinxcontrib_terraform.markup import TerraformDomain

    app.add_domain(TerraformDomain)
    app.connect("builder-inited", _set_domain_app)

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }


def _set_domain_app(app: Sphinx) -> None:
    """
    Remember the application in our domain.

    ``BuildEnvironment.app`` is deprecated and has no public replacement, so
    we keep our own reference.  The domain is the right place for it: it is
    created by the environment, which is rebuilt (or unpickled) on each run.
    """
    domain = app.env.get_domain(DOMAIN_NAME)
    domain.app = app  # type: ignore


def get_config_terraform_comment_markup(env: BuildEnvironment) -> str:
    configured = env.config.terraform_comment_markup

    return str(configured)


def get_config_terraform_sources(
    env: BuildEnvironment,
) -> dict[str, Path]:
    configured = env.config.terraform_sources

    if not configured or not isinstance(configured, (str, dict, Path)):
        raise SphinxTerraformError(
            t__(
                "No terraform sources where configured in conf.py. "
                "Please provide a value to 'terraform_sources'."
            )
        )

    if isinstance(configured, (str, Path)):
        configured = {Path(configured).name: configured}

    for name in configured:
        path = Path(configured[name])
        if not path.is_absolute():
            path = Path(env.project.srcdir, path)
        configured[name] = path

    return configured


def get_env(app_or_env: Sphinx | BuildEnvironment) -> BuildEnvironment:
    if isinstance(app_or_env, BuildEnvironment):
        return app_or_env
    if isinstance(app_or_env.env, BuildEnvironment):
        return app_or_env.env
    raise SphinxTerraformError("Build environment not ready.")


def get_app(app_or_env: Sphinx | BuildEnvironment) -> Sphinx:
    if isinstance(app_or_env, BuildEnvironment):
        app = getattr(app_or_env.get_domain(DOMAIN_NAME), "app", None)
        if app is None:
            raise SphinxTerraformError("Sphinx application not ready.")
        return app
    return app_or_env


def get_builder(app_or_env: Sphinx | BuildEnvironment) -> Builder:
    app = get_app(app_or_env)
    if isinstance(app.builder, Builder):
        return app.builder

    raise SphinxTerraformError("Builder not ready.")


def get_highlighter(
    app_or_env: Sphinx | BuildEnvironment,
) -> PygmentsBridge:
    builder = get_builder(app_or_env)

    if hasattr(builder, "highlighter"):
        return builder.highlighter  # type: ignore

    raise SphinxTerraformError("Unsupported builder.")

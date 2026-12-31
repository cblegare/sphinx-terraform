"""
This is **not** an API.
"""

from pathlib import Path

from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.config import Config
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
    app.add_config_value("terraform_undoc_members", "", "env", [str, bool])
    app.add_config_value(
        "terraform_outputs_dedup_variables", False, "env", [bool]
    )
    app.add_config_value("terraform_exclude_members", [], "env", [list, tuple])
    app.add_config_value("terraform_private_members", False, "env", [bool])
    from sphinxcontrib_terraform.markup import TerraformDomain

    app.add_domain(TerraformDomain)
    app.connect("config-inited", _check_config)
    app.connect("builder-inited", _set_domain_app)

    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }


def _check_config(app: Sphinx, config: Config) -> None:
    """
    Fail early on a bad configuration.
    """
    _parse_undoc_members(config.terraform_undoc_members)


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


UNDOC_MEMBERS_MODES = ("silent", "warning", "error")
"""
What to do about undocumented members that are included.
"""


def _parse_undoc_members(configured: str | bool) -> str | None:
    """
    Convert the ``terraform_undoc_members`` value.

    Example:
        >>> _parse_undoc_members("")
        >>> _parse_undoc_members(False)
        >>> _parse_undoc_members(True)
        'silent'
        >>> _parse_undoc_members(" Warning ")
        'warning'
        >>> _parse_undoc_members("loud")
        Traceback (most recent call last):
            ...
        sphinxcontrib_terraform.SphinxTerraformError: Invalid value 'loud' for terraform_undoc_members: it must be one of silent, warning, error, or be left empty.
    """
    if isinstance(configured, bool):
        return "silent" if configured else None
    mode = configured.strip().lower()
    if mode in ("", "none"):
        return None
    if mode not in UNDOC_MEMBERS_MODES:
        raise SphinxTerraformError(
            f"Invalid value {configured!r} for terraform_undoc_members: "
            f"it must be one of {', '.join(UNDOC_MEMBERS_MODES)}, "
            "or be left empty."
        )
    return mode


def get_config_terraform_undoc_members(env: BuildEnvironment) -> str | None:
    """
    The default for ``:undoc-members:``, or ``None`` to leave them out.
    """
    return _parse_undoc_members(env.config.terraform_undoc_members)


def get_config_terraform_exclude_members(env: BuildEnvironment) -> set[str]:
    """
    The names that the ``tf:auto*`` directives leave out by default.
    """
    return {str(name) for name in env.config.terraform_exclude_members}


def get_config_terraform_private_members(env: BuildEnvironment) -> bool:
    """
    The default for ``:private-members:``.
    """
    return bool(env.config.terraform_private_members)


def get_config_terraform_outputs_dedup_variables(env: BuildEnvironment) -> bool:
    """
    The default for ``:dedup-variables:``.
    """
    return bool(env.config.terraform_outputs_dedup_variables)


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

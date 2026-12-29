.. _changelog:

#########
Changelog
#########

this project will adheres to `Semantic Versioning`_.

.. _Semantic Versioning: https://semver.org/spec/v2.0.0.html

.. _release-1.7.0:

1.7.0 - 2026-12-29
==================

Documents know which module they are in.

Added
-----

* Documents located inside a module folder no longer need
  :rst:dir:`tf:currentmodule`.  The module is the nearest folder with
  ``*.tf`` files, up to the source folder.  A bare
  :rst:dir:`tf:currentmodule` now turns this off.

Fixes
-----

* Cross-references in the comment of a definition are now relative to the
  module of the definition, instead of the module of the page that
  documents it.
* The source code index (``sphinxcontrib_terraform.viewcode``) no longer
  fails when only submodules have documented definitions, and now lists
  submodules.

.. admonition:: Downloads

    :release:`1.7.0`

.. _release-1.6.2:

1.6.2 - 2026-12-29
==================

Cross-references stay within the current module, and blocks are found after
multi-line strings.

Fixes
-----

* A cross-reference without a module path now prefers the module set by
  :rst:dir:`tf:currentmodule` when several modules have a match, instead of
  warning about many candidates.  The warning now names the modules and the
  location, and has the type ``ref.tf``.
* Blocks following a block with a multi-line string interpolation, like
  ``"${jsonencode([ ... ])}"`` spread over several lines, are no longer
  missed by the ``tf:auto*`` directives.  Braces in such strings and in
  heredocs are now ignored when finding the end of a block.

.. admonition:: Downloads

    :release:`1.6.2`

.. _release-1.6.1:

1.6.1 - 2026-12-29
==================

Cross-references no longer match by substring.

Fixes
-----

* A cross-reference name now has to match a whole name, or its trailing
  dotted parts, instead of any part of it.  Previously ``:tf:output:`name```
  also matched ``role_name`` and ``name_suffix``, so the reference was
  ambiguous and did not resolve.  Shortened references such as
  ``:tf:resource:`baz``` for ``foo_resource.baz`` keep working.

.. admonition:: Downloads

    :release:`1.6.1`

.. _release-1.6.0:

1.6.0 - 2026-12-29
==================

Hiding members from the automatic directives.

Added
-----

* New configuration value :confval:`terraform_exclude_members`, a list of
  names that the ``tf:auto*`` directives leave out unless ``:members:`` names
  them.
* New option ``:private-members:`` and configuration value
  :confval:`terraform_private_members`.  Names starting with ``_`` are now
  left out of the ``tf:auto*`` directives, unless they are enabled this way
  or named in ``:members:``.

.. admonition:: Downloads

    :release:`1.6.0`

.. _release-1.5.1:

1.5.2 - 2026-12-29
==================

Fixing a fix. The bugfix introduced a new bug that needed fixing.

Fixes
-----

* New regex for matching variables and outputs.

.. admonition:: Downloads

    :release:`1.5.1`

1.5.1 - 2026-12-29
==================

Ensure cross-reference links resolve again.

Fixes
-----

* Cross-references with a module path, like ``:tf:variable:`my-module/name```,
  now resolve when the module name contains ``-`` or ``.``, and when the path
  is a submodule path relative to the only configured source.

.. admonition:: Downloads

    :release:`1.5.1`

.. _release-1.5.0:

1.5.0 - 2026-12-28
==================

Added more configuration.

Added
-----

* Support for the global flags: ``terraform_undoc_members`` and
  ``terraform_outputs_dedup_variables``
* New option for ``autooutput``, ``:dedup_variables:``, to make sure that
  names that exists both as variables and outputs are not documented twice.

.. admonition:: Downloads

    :release:`1.5.0`

.. _release-1.4.0:

1.4.0 - 2026-12-28
==================

Adding support for ``check`` and ``action`` blocks.

Added
-----

* New directives ``.. :tf:check::`` and ``.. :tf:action::`` for documenting
  Terraform ``check`` and ``action`` blocks, with the roles ``:tf:check:`` and
  ``:tf:action:`` for cross-referencing them.
* New directives ``.. :tf:autoresource::``, ``.. :tf:autodata::``,
  ``.. :tf:autocheck::`` and ``.. :tf:autoaction::`` for generating a list of
  all resources, data sources, checks and actions in a module.  They support
  the same options as ``.. :tf:autovariable::``.

* New configuration values :confval:`terraform_undoc_members` and
  :confval:`terraform_outputs_dedup_variables` to set the default of the
  ``:undoc-members:`` and ``:dedup-variables:`` options.
* ``:undoc-members: none`` and ``:dedup-variables: false`` to override
  these defaults in a single directive.

Fixes
-----

* Source code pages (``sphinxcontrib_terraform.viewcode``) no longer fail to
  highlight files containing ``check`` and ``action`` blocks, which made
  Sphinx emit a lexing warning.

.. admonition:: Downloads

    :release:`1.4.0`

.. _release-1.3.0:

1.3.0 - 2026-12-28
==================

Adding directives ``autovariable`` and ``autooutput``.

Added
-----

* New directives ``.. :tf:autovariable::`` and ``.. :tf:autooutput::`` for
  generating list of all variables in a module.
* Proper support for options ``:no-index:`` and ``:no-index-entry:``.

Changed
-------

* Lower required version of Sphinx raised to ``7.2`` to not have to deal with
  the deprecated ``:noindex:`` option.

.. admonition:: Downloads

    :release:`1.3.0`

.. _release-1.2.0:

1.2.0 - 2026-12-28
==================

Adding ``currentmodule`` support.

Added
-----

* New directive ``.. :tf:currentmodule:: ...`` for setting the module
  implicitly for the rest of the document.

Changed
-------

* ``:module:`` (and ``currentmodule``) now support paths using ``/`` as
  seperator.
* ``:rootmodule:`` is now marked as obsolete, and will likely be removed later.

Fixes
-----

* Terraform resource may now be one-liners without it causing an error.

.. admonition:: Downloads

    :release:`1.2.0`

.. _release-1.1.1:

1.1.1 - 2026-12-28
==================

Support for variables and outputs with the same name.

Fixes
-----

* Docs no longer leak over between ``:tf:variable:`` and ``:tf:output:`` when
  the variable has the same name.

.. admonition:: Downloads

    :release:`1.1.1`

.. _release-1.1.0:

1.1.0 - 2026-12-28
==================

Added new build targets.

Added
-----

* Support for new build targets: ``dummy``, ``man``, ``text`` and ``xml``.
* ``make man`` and ``make text`` as first class build targets.
* Test example content is correct against ``text`` target verbatim.

Changed
-------

* Renamed ``make docs`` to ``make html``.
* Example tests (formerlly ``e2etest``) now targets ``text``, not ``html``.
* The full documentation is built, but not deployed with ``html`` on all PR commits.

.. admonition:: Downloads

    :release:`1.1.0`

.. _release-1.0.0:

1.0.0 - 2026-12-27
==================

Adopted the project and made everything work with up-to-date Sphinx, newer
Python and Github Action.

Added
-----

* ``Makefile`` as a wrapper for all needed commands.
* Github Action for testing all Python versions 3.10 through 3.15.
* Github Action for publishing documentation to Github Pages.
* Github Action for deploying package to PyPI.

Changed
-------

* Renamed the project from ``sphinx-terraform`` to ``sphinxcontrib-terraform``.
* Moved all configurations into ``pyproject.toml``.
* Moved all dependencies into ``pyproject.toml``.
* Replace individual linting/formatting tools like ``black``, ``flake8``,
  ``isort`` and ``mypy`` with ``ruff`` and ``ty``.
* Switch to more modern type hint logic
* Sphinx version requirement raised from 3 to 7.
* Converted ``e2etest`` into a valid ``pytest`` test.
* Versioning through simpler ``VERSION`` file.
* Change the author to Jonathan Feinberg.
* Updated lower bound Python to 3.10.

Fixes
-----

* Lots of minor fixes to deal with newer version of Sphinx.

Removed
-------

* Nox testing suite.
* SCM dependencies and automatic releases.
* The full Gitlab-CI configuration.
* Statement ``from __future__ import annotations`` no longer required everywhere.

.. admonition:: Downloads

    :release:`1.0.0`


.. _release-0.2:

0.2 - 2022-03-15
================

.. admonition:: Downloads

    :release:`0.2`


Added
-----

*   Added :confval:`terraform_comment_markup` and the ``:markup:`` option
    in :ref:`directives` to allow mixing Markdown and RestructuredText.
    See :ref:`markdown` for details.


.. _release-0.1:

0.1 - 2022-02-15
================

.. admonition:: Downloads

    :release:`0.1`


Added
-----

*   Directives for documenting Terraform resources, data, variables and
    modules. See :ref:`directives`.
*   Roles for cross-referencing Terraform resources, data, variables and
    modules. See :ref:`roles`.
*   Domain Index.
*   Link to source code similar to :mod:`sphinx.ext.viewcode`.

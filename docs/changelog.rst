.. _changelog:


#########
Changelog
#########

All releases are available in the project `releases page`_.

All notable changes to this project will be documented in this file.

The format is based on `Keep a Changelog`_, and this project will adheres to
`Semantic Versioning`_ from version 1.0 and after.

.. _releases page: https://gitlab.com/exfo/products/tandm/basecamp/sphinxexfo/-/releases
.. _Keep a Changelog: https://keepachangelog.com/en/1.0.0/
.. _Semantic Versioning: https://semver.org/spec/v2.0.0.html


.. _release-1.0:


1.0 - 2026-12-27
================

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
* Replace individual linting/formatting tools like ``black``, ``flake8``, ``isort`` and ``mypy`` with ``ruff`` and ``ty``.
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

    :release:`1.0`


.. _release-0.2:

0.2 - 2022-03-15
================

.. admonition:: Downloads

    :release:`0.2`


Added
-----

*   Added :confval:`terraform_comment_markup` and the ``:markup:`` option
    in :ref:`directives` to allow mixing Markdown and RestructuredText.
    See :ref:`markdown` for details. (:mr:`5`)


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

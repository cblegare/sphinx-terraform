.. _usage:

###########
User manual
###########

|project| will extract RestructuredText_ documentation string
(and Markdown if you are using the MyST_ parser)
from comments in HCL_ code. For details about using Markdown,
see :ref:`markdown`.

.. hint:: This documentaton uses RestructuredText when providing examples,
    but the equivalent MyST-compatible markup should work.

Documenting your Terraform files
================================

In order for |project| to parse documentation from HCL comments properly,
the documentation markup text **must** be consistently indented.

.. tabs::

    .. tab:: Good comment indent

        .. code-block:: tf

            # This summary line start at a 2 characters indentation
            #
            # All the remaining docs are assumed to have the same starting
            # indent.
            #
            #     so this line will render as a block quote in RestructuredText
            resource "foo_resource" "some-resource" {
            }

    .. tab:: Bad comment indent

        .. code-block:: tf

            #   This summary line start at a 4 characters indentation
            #
            # Comment starting at 2 chars will get cut.
            resource "foo_resource" "some-resource" {
            }

Also, |project| does not care what kind of comment you use, multiline or not.

.. tabs::

    .. tab:: ``#`` comments

        .. code-block:: tf

            ###
            # Hashtag single line comments are valid!
            #
            # This is the recommended way of writing comments.
            resource "foo_resource" "some-resource" {
            }

    .. tab:: ``/** ... */`` comments

        .. code-block:: tf

            /******
             * Multi line comments also are valid!
             */
            resource "foo_resource" "some-resource" {
            }

    .. tab:: ``//`` comments

        .. code-block:: text

            // Hashtag single line comments are valid!
            //
            // But ``#`` are prefered.
            resource "foo_resource" "some-resource" {
            }

    .. tab:: Mixed style comments

        .. code-block:: text

            /* Mixing things is also valid */
            #
            #  But please
            // Don't do this
            #
            # Use ``#`` instead.
            resource "foo_resource" "some-resource" {
            }

.. important:: **It is best to use the idiomatic HCL style.**

    While |project| is quite flexible about HCL code formatting
    and conventions, you can save yourself some trouble by formatting your
    code with ``terraform fmt``

    This also applies to comments:

        The ``#`` single-line comment style is the default comment style
        and should be used in most cases. Automatic configuration formatting
        tools may automatically transform ``//`` comments into ``#`` comments,
        since the double-slash style is not idiomatic.

        -- https://www.terraform.io/language/syntax/configuration#comments


.. _markdown:

Using Markdown
==============

Thanks to the MyST_ parser, you can write `Markdown markup <MarkdownLanguage>`_
in both the documentation source files and HCL source files.

.. versionchanged:: 0.2
    |project| supports mixing Markdown and RestructuredText.

To use Markdown, you need the ``markdown`` extra dependencies:

.. code-block:: shell

    $ pip install sphinxcontrib-terraform[markdown]

Make sur the MyST parser is properly enabled and configured in
:mod:`conf`.
See the `MyST parser documentation <https://myst-parser.readthedocs.io/en/latest/>`__.

#.  **By default**, |project| will expect the HCL comments to be written
    in the same markup language as the documentation source file they are
    included from.

    This means that when the :rst:dir:`tf:resource` directive used from
    a RestructedText file will expect ResctructedText in the HCL comment,
    and will respectively expect Markdown when used from a Mardown file.

#.  **Configuration** can set the expected markup language for all HCL
    comment using the :confval:`terraform_comment_markup` configuration.

#.  **Locally**, the ``:markup:`` directive option can be used to force
    a markup language for a given HCL definition.

.. tip:: While the MyST parser does a very good job at providing the very
    popular Markdown markup language into the Sphinx ecosystem, there are
    some remaining compatibility issues and is arguably more verbose than
    the traditional RestructuredText syntax.

    On the other hand, RestructuredText simply does exist in the Terraform
    ecosystem, while there are a few tools for generating documentation
    from Markdown comments in HCL files.

    A **compromise** could be to use

    *   RestructuredText for the regular documentation prose
    *   Markdown in HCL comments, leveraging the
        :confval:`terraform_comment_markup` configuration key.


.. _tf-modules:

Documenting multiple Terraform modules
======================================

A Terraform module is a directory containing Terraform definition files
and other modules.

.. tip:: In Terraform, **files** have no structural meaning.

For details, see :term:`module`, :term:`root module` and :term:`submodule`
from our :ref:`glossary`.

**Example**
    The following example illustrates exactly how module names work.

    Given the following filesystem layout

    .. code-block:: text

        /some/path/to/your/project/
        └── terraform/
            ├── main.tf
            ├── first_sub_module/
            │   ├── main.tf
            │   └── sub_sub_module/
            │       └── main.tf
            └── second_sub_module/
                └── main.tf

    the following |project| configuration within a ``conf.py`` are
    **equivalent**:

    .. code-block:: python

        terraform_sources = {
            "terraform": "/some/path/to/your/project/terraform"
        }

    .. code-block:: python

        terraform_sources = "/some/path/to/your/project/terraform"

    This would define the following module **fullnames**:

    *   ``terraform`` (this one is the **root module**)
    *   ``terraform/first_sub_module``
    *   ``terraform/first_sub_module/sub_sub_module``
    *   ``terraform/second_sub_module``


.. _viewcode:

Embedding Terraform code
========================

You can embed your documented Terraform code in the HTML pages.

For each Terraform file containing a :ref:`documented <directives>`
definition, a separate HTML page is output with a highlighted version
of the source code.  All definitions also get a link to the highlighted
source code, and all documented highighted source code get a link back
to the definition documentation.

To enable this feature, add the ``sphinxcontrib_terraform.viewcode`` extension
to your :mod:`conf`:

.. code-block:: python
    :caption: conf.pf

    extensions = [
        # other extensions ...
        "sphinxcontrib_terraform",
        "sphinxcontrib_terraform.viewcode",  # <- this one right here!
    ]


.. warning:: While |project| is lenient with non idiomatic HCL code style,
    Pygments_, our syntax highlighter, can be picky in some cases and refuse
    to highlight your code.  To prevent this, use idiomatic HCL code style.
    The ``terraform fmt`` command can be put to good use in this case.

    .. _Pygments: https://pygments.org/


This is inspired by :mod:`sphinx.ext.viewcode`.  See :ref:`examples` to see
it in action.


Indices
=======

|project| generate one domain index.  You can link to it with the following
role:

.. code-block:: rst

    :ref:`tf-definitionsindex`

Which would produce the following link: :ref:`tf-definitionsindex`.

.. _RestructuredText: https://en.wikipedia.org/wiki/ReStructuredText
.. _MarkdownLanguage: https://en.wikipedia.org/wiki/Markdown
.. _MyST: https://myst-parser.readthedocs.io/en/latest/
.. _HCL: https://github.com/hashicorp/hcl


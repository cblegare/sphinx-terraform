.. _reference:

#########
Reference
#########

|project| provides new markup (roles and directives) to document your
Terraform projects. Several Terraform definition types are supported.

Since |project| can document many **root modules** within the same
documentation projects, as well as any sub-modules, you may need to provide
the ``:module:`` option, or :rst:dir:`tf:currentmodule`, in non-trivial
module layouts.

For details about how |project| can manage multiple Terraform modules, see
:ref:`tf-modules`.


.. _directives:

Directives
==========

.. tip:: Using this directive is what makes the ✨*magic*✨ happen.

|project| provides the following :ref:`sphinx:rst-directives` to include
the documentation found within your HCL source files.

.. rst:directive:: tf:resource

    Include documentation from a `Terraform resource`_.

    .. tip:: Cross-reference these definitions with the
        :rst:role:`tf:resource` role.

    .. rst:directive:option:: module
        :type: path-ish string

        The module of the definition, as a ``/`` separated path.  Its first
        segment may be the name of a root module, as in ``root/sub``.  When
        it is not the name of a configured root module and only one root
        module is configured, the whole value is a submodule path of that
        root module.

        This option is required when you have **more than one**
        :term:`root module` configured in :confval:`terraform_sources`, and
        when you are documenting a definition within a :term:`submodule`
        (not directly in the root module).

        **Example**
            .. code-block:: rst

                .. tf:resource:: foo_resource.bar
                    :module: other_terraform

                .. tf:output:: sub_output
                    :module: submodule/sub

            The second one would render as

            .. tf:output:: sub_output
                :module: submodule/sub

    .. tip:: Set the module once per file with :rst:dir:`tf:currentmodule`
        instead of repeating the options.

    .. tip:: Instead of using the ``:module:`` option above, you can also
        specify the module path within the signature like so:

        .. code-block:: rst

            .. tf:variable:: submodule/sub/submodule-input

        Would render as

        .. tf:variable:: submodule/sub/submodule-input

        .. _Terraform resource: https://www.terraform.io/language/resources

    .. rst:directive:option:: no-index
        :type: no value

        Do not make this definition a target.  It gets no anchor, cannot be
        cross-referenced and is left out of the indices.  Use it to document
        a definition a second time without duplicates.  This works like the
        option of the same name in other domains.

    .. rst:directive:option:: no-index-entry
        :type: no value

        Keep the anchor and the cross-reference target, but add no entry to
        the general index.

    .. rst:directive:option:: markup
        :type: string

        .. versionadded:: 0.2

        Force the expected markup language for a HCL definition.
        See :ref:`markdown` for details.

.. rst:directive:: tf:currentmodule

    .. versionadded:: 1.2

    Set the module for the Terraform directives that follow in the current
    file, so ``:module:`` can be left out.  The argument is a ``/`` separated
    path such as ``root`` or ``root/sub``.  The ``:module:`` option, and a
    module path in the signature, take precedence.

    .. note::

        .. versionchanged:: 1.7

        Documents that are located inside a module folder, that is also inside
        one of the folders in :confval:`terraform_sources`, do not need this
        directive.  The module is the nearest folder, from the document and
        up to the source folder, that holds ``*.tf`` files.  A folder without
        ``*.tf`` files, like ``docs``, is not a module, and the document is
        then in the module the folder belongs to.

        Use the directive to document another module than the one the
        document is in.  Without an argument, no module is current at all,
        and the module found from the location of the document is not used
        either.

    The cross-references in the comments of a definition are always relative
    to the module of the definition, whichever page documents it.

    .. code-block:: rst

        .. tf:currentmodule:: submodule/sub

        .. tf:variable:: submodule-input

.. rst:directive:: tf:autovariable

    .. versionadded:: 1.3

    Document all the variables of a module, in alphabetical order.  This is
    the same as writing one :rst:dir:`tf:variable` for each of them.

    The argument is the module, written like the ``:module:`` option of the
    other directives.  It can be left out when :rst:dir:`tf:currentmodule` is
    set, or when only one root module is configured.

    .. code-block:: rst

        .. tf:autovariable:: submodule/sub
            :exclude-members: internal

    Variables without documentation are left out, unless
    ``:undoc-members:`` is given or :confval:`terraform_undoc_members` says
    otherwise.

    .. rst:directive:option:: members
        :type: comma separated names

        Only include these variables.  Without a value, all variables are
        included, which is the default.

    .. rst:directive:option:: exclude-members
        :type: comma separated names

        Leave these variables out, in addition to those in
        :confval:`terraform_exclude_members`.  Unlike that value, this option
        also wins over ``:members:``.

    .. rst:directive:option:: private-members
        :type: true or false (optional)

        .. versionadded:: 1.6

        Also include the variables whose name starts with ``_``.  These are
        left out otherwise.  Without this option,
        :confval:`terraform_private_members` decides, and ``false`` hides
        them anyway.  A private variable named in ``:members:`` is always
        included.

    .. rst:directive:option:: undoc-members
        :type: silent, warning or error (optional)

        Also include the variables that have no documentation. This also
        applies to variables named in ``:members:``.  Without this option,
        :confval:`terraform_undoc_members` decides.  The value tells what to
        do about each variable included this way:

        ``silent``
            Include it as is.  This is the default when no value is given.

        ``warning``
            Include it as is, and emit a warning for it.  The warning type is
            ``tf.undocumented``.

        ``error``
            Stop the build with an error naming the undocumented variables.

        ``none``
            Leave them out, even if :confval:`terraform_undoc_members` is set.

    .. rst:directive:option:: no-index
        :type: no value

        Passed on to every generated definition, see the ``no-index`` option
        of :rst:dir:`tf:resource`.

    .. rst:directive:option:: no-index-entry
        :type: no value

        Passed on to every generated definition, see the ``no-index-entry``
        option of :rst:dir:`tf:resource`.

    The documents using it are rebuilt when any Terraform file of the module
    changes.

.. rst:directive:: tf:autooutput

    .. versionadded:: 1.3

    Document all the outputs of a module, in alphabetical order.  It works
    like :rst:dir:`tf:autovariable`, with the same options for outputs, and
    one more.

    .. rst:directive:option:: dedup-variables
        :type: true or false (optional)

        .. versionadded:: 1.5

        Leave out the outputs that have a variable with the same name in
        the module, whether that variable is documented or not.  Without
        this option, :confval:`terraform_outputs_dedup_variables` decides.
        ``false`` includes them anyway.

    .. code-block:: rst

        .. tf:autooutput::
            :dedup-variables:

.. rst:directive:: tf:autoresource

    .. versionadded:: 1.4

    Document all the resources of a module, in alphabetical order.  It works
    like :rst:dir:`tf:autovariable`, with the same options.  Members are
    named like the argument of :rst:dir:`tf:resource`, for instance
    ``foo_resource.bar``.

.. rst:directive:: tf:autodata

    .. versionadded:: 1.4

    Document all the data sources of a module, in alphabetical order.  It
    works like :rst:dir:`tf:autoresource`, for :rst:dir:`tf:data`.

.. rst:directive:: tf:autocheck

    .. versionadded:: 1.4

    Document all the checks of a module, in alphabetical order.  It works
    like :rst:dir:`tf:autovariable`, for :rst:dir:`tf:check`.

.. rst:directive:: tf:autoaction

    .. versionadded:: 1.4

    Document all the actions of a module, in alphabetical order.  It works
    like :rst:dir:`tf:autoresource`, for :rst:dir:`tf:action`.

.. rst:directive:: tf:data

    Works exactly the same way as :rst:dir:`tf:resource`.

.. rst:directive:: tf:variable

    Works exactly the same way as :rst:dir:`tf:resource`.

.. rst:directive:: tf:output

    Works exactly the same way as :rst:dir:`tf:resource`.

.. rst:directive:: tf:check

    .. versionadded:: 1.4

    Works exactly the same way as :rst:dir:`tf:resource`, for a ``check``
    block.  Its argument is the name of the check.

.. rst:directive:: tf:action

    .. versionadded:: 1.4

    Works exactly the same way as :rst:dir:`tf:resource`, for an ``action``
    block.  Its argument is the action type and name, like
    ``foo_invoke.deploy``.

.. rst:directive:: tf:module

    This directive does not document a :term:`module`, but a
    :term:`module block`, which is the *calling* of a child module.

    Works exactly the same way as :rst:dir:`tf:resource`.


.. _roles:

Roles
=====

|project| provides the following :term:`roles` to create inline
cross-references (hyperlinks) to your definitions' documentation.

.. tip:: |project| will keep track of all these cross-references and add
    them to the :ref:`genindex` as well under their respective target entry.

Roles that cross-references HCL definitions can be quite flexible.
|project| will be as permissive as possible to resolve cross-references.
If your definitions across all *modules* and *submodules* minimize naming
conflicts, you might be able to keep the *role* markup concise.

.. rst:role:: tf:resource

    Cross reference a documented Terraform resource as defined using the
    :rst:dir:`tf:resource` directive.

    Example:
        Here is some markup text followed by its rendered result.

        .. code-block:: rst

            You really should check out :tf:resource:`basic/foo_resource.baz`.

            Since we dont have deep modules or several root module, we can
            even shorten this to :tf:resource:`foo_resource.baz`. And since
            we might be in luck, we can even try the shortest thing with
            :tf:resource:`baz`, but that will only work if ``baz`` does
            not collide with any other ``resource`` object.

        Would render as

            You really should check out :tf:resource:`basic/foo_resource.baz`.

            Since we dont have deep modules or several root module, we can
            even shorten this to :tf:resource:`foo_resource.baz`. And since
            we might be in luck, we can even try the shortest thing with
            :tf:resource:`baz`, but that will only work if ``baz`` does
            not collide with any other ``resource`` object.

.. rst:role:: tf:data

    Cross reference a documented Terraform module call as defined using
    the :rst:dir:`tf:data` directive.

    This role works exactly the same as the :rst:role:`tf:resource`.

.. rst:role:: tf:variable

    Cross reference a documented Terraform input variable as defined using
    the :rst:dir:`tf:variable` directive.

    This role works exactly the same as the :rst:role:`tf:resource`.

.. rst:role:: tf:output

    Cross reference a documented Terraform input variable as defined using
    the :rst:dir:`tf:output` directive.

    This role works exactly the same as the :rst:role:`tf:resource`.

.. rst:role:: tf:check

    .. versionadded:: 1.4

    Cross reference a documented Terraform check as defined using the
    :rst:dir:`tf:check` directive.

    This role works exactly the same as the :rst:role:`tf:resource`.

.. rst:role:: tf:action

    .. versionadded:: 1.4

    Cross reference a documented Terraform action as defined using the
    :rst:dir:`tf:action` directive.

    This role works exactly the same as the :rst:role:`tf:resource`.

.. rst:role:: tf:module

    Cross reference a documented Terraform module call as defined using
    the :rst:dir:`tf:module` directive.

    This role works exactly the same as the :rst:role:`tf:resource`.


.. _configuration:

Configuration
=============

|project| can use the following configuration from your :mod:`conf`.

.. confval:: terraform_sources

    *required*

    Can be either

    **A string**
        that provide the path to your Terraform root module. The root module
        name will default to the Terraform root module folder name.

    **A dictionary**
        that maps root module names to path to Terraform root modules.


.. confval:: terraform_comment_markup

    .. versionadded:: 0.2

    *optional*

    Tell the markup language |project| should expected to find in HCL comments.
    See :ref:`markdown` for details.

    Accepted values are (case insensitive)

    *   ``md``, ``markdown``, ``myst`` for using Markdown
    *   Any other truthy value means RestructuredText


.. confval:: terraform_undoc_members

    .. versionadded:: 1.5

    *optional*

    The default for the ``:undoc-members:`` option of the ``tf:auto*``
    directives, used when the directive does not have the option.  See
    :rst:dir:`tf:autovariable`.

    Accepted values are (case insensitive)

    *   ``silent`` or ``True``: include members without documentation
    *   ``warning``: include them, with a warning for each
    *   ``error``: stop the build when one is included
    *   Empty (the default), ``none`` or ``False``: leave them out

    A directive can override it with ``:undoc-members: none`` or any of the
    values above.


.. confval:: terraform_exclude_members

    .. versionadded:: 1.6

    *optional*

    A list of names that none of the ``tf:auto*`` directives include, for
    example ``["internal"]``.  It defaults to an empty list.  The names apply
    to every kind of block, and to every module.  Resources and data sources
    are written with a dot, like ``foo_server.web``.

    A directive can still include a name by listing it in ``:members:``.

    .. code-block:: python

        terraform_exclude_members = ["internal", "foo_disk.plain"]


.. confval:: terraform_private_members

    .. versionadded:: 1.6

    *optional*

    The default for the ``:private-members:`` option of the ``tf:auto*``
    directives, used when the directive does not have the option.  It
    defaults to ``False``, which leaves out all names starting with ``_``.
    Set it to ``True`` to include them everywhere.


.. confval:: terraform_outputs_dedup_variables

    .. versionadded:: 1.5

    *optional*

    The default for the ``:dedup-variables:`` option of
    :rst:dir:`tf:autooutput`, used when the directive does not have the
    option.  It defaults to ``False``.

    A directive can override it with ``:dedup-variables: false`` (or
    ``true``).

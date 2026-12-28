The module :tf:module:`foobar` is declared in the root module, and the
variable :tf:variable:`submodule/sub/submodule-input` is defined in its
submodule ``sub``.

.. tf:currentmodule:: submodule

.. tf:module:: foobar

.. tf:currentmodule::

.. tf:variable:: submodule-input
    :module: submodule/sub

.. tf:output:: submodule/sub/sub_output

.. tf:currentmodule:: submodule/sub

.. tf:data:: sub_data.qux

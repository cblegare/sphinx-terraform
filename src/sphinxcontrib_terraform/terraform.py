from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterator
from enum import Enum
from pathlib import Path
from typing import (
    Any,
    NamedTuple,
    Protocol,
    TypeVar,
)

from sphinx.environment import BuildEnvironment
from sphinx.util.logging import getLogger

from sphinxcontrib_terraform import (
    SphinxTerraformError,
    get_config_terraform_sources,
)
from sphinxcontrib_terraform.code import CodePosition, CodeSpan
from sphinxcontrib_terraform.i18n import t__

log = getLogger(__name__)

_TerraformModule = TypeVar("_TerraformModule", bound="TerraformModule")


class TerraformModule(NamedTuple):
    """
    Represent a Terraform module.

    A Terraform module is a directory containing Terraform definition files.
    and other modules.

    This implementation extends the meaning of Terraform modules for our
    documentation purposes by giving the each module a :attr:`~name` and
    a :attr:`~fullname`.

    The top-most module is called the **root** module.

    The root module name comes from the documentation configuration. See
    :confval:`terraform_sources`.  Its *fullname* is the same as its
    name.

    Sub modules are named by their directory name and their *fullname* is
    derived from their parents names using slashes (``/``) as separators.

    Example:
        .. code-block:: text

            └── root_module/
                ├── main.tf
                ├── first_sub_module/
                │   ├── main.tf
                │   └── sub_sub_module/
                └── second_sub_module/
                    └── main.tf

        defines the following module fullnames:

        *   ``root_module``
        *   ``root_module/first_sub_module``
        *   ``root_module/first_sub_module/sub_sub_module``
        *   ``root_module/second_sub_module``

    .. tip:: In Terraform, **files** have no structural meaning.
    """

    root_name: str
    root_path: Path
    name: str
    path: Path
    fullname: str

    @classmethod
    def from_module_path(
        cls: type[_TerraformModule],
        env: BuildEnvironment,
        module_path: str | Path = "",
    ) -> _TerraformModule:
        """
        Build a module from a ``/`` separated path.

        The first segment is the root module name if it is one of the
        configured sources.  If it is not, and exactly one source is
        configured, the whole path is a submodule path of that source.
        """
        if not module_path:
            return cls.from_module_parts(env)
        root, *rest = Path(module_path).parts
        sources = get_config_terraform_sources(env)
        if root not in sources and len(sources) == 1:
            return cls.from_module_parts(env, None, "/".join((root, *rest)))
        return cls.from_module_parts(env, root, "/".join(rest))

    @classmethod
    def from_module_parts(
        cls: type[_TerraformModule],
        env: BuildEnvironment,
        root_module_name: str | None = None,
        submodule: str | Path = "",
    ) -> _TerraformModule:
        root = cls._find_root(env, root_module_name)

        if not submodule:
            return root

        path = Path(submodule)
        if not path.is_absolute():
            path = root.path.joinpath(path)

        name = str(path.relative_to(root.path))
        fullname = f"{root.name}/{name}"

        return cls(root.name, root.path, name, path.resolve(), fullname)

    @classmethod
    def _find_root(
        cls: type[_TerraformModule],
        env: BuildEnvironment,
        root_module_name: str | None = None,
    ) -> _TerraformModule:
        sources = get_config_terraform_sources(env)
        if len(sources) == 1:
            root_name, root_path = next(iter(sources.items()))
        elif root_module_name is None:
            raise SphinxTerraformError(
                t__("Can't determine the proper terraform source to use.")
            )
        else:
            try:
                root_name = root_module_name
                root_path = sources[root_name]
            except KeyError as e:
                raise SphinxTerraformError(
                    t__(
                        "Unknown Terraform source '%s'. "
                        "Please review 'terraform_sources' in conf.py."
                    )
                    % root_module_name
                ) from e
        return cls(
            root_name,
            root_path.resolve(),
            root_name,
            root_path.resolve(),
            root_name,
        )

    def __str__(self) -> str:
        return self.fullname


class HclSignature(Protocol):
    """
    Signature of a Hashicorp Configuration Language (HCL) body element.

    This does not consider anything regarding a block's definition body,
    only its signature.  All signature **must** be defined on a single
    line of HCL code, as per the grammar.

    In the context of Terraform, which is a software that uses HCL by default
    for its configuration, HCL signatures are **unique in a given module**.
    Even sub module can have some signature equivalent to one of its parents
    ones without conflicts.

    Body elements can be one of the following.

    **Blocks**
        Blocks are multi line definitions.  Their pseudo-grammar is

        .. code-block:: bnf

            Block = Identifier (StringLit|Identifier)* "{" Newline Body "}" Newline;

        A block's *signature* is anything **before** the opening scope
        (``{``)

    **One line blocks**
        One line blocks are the same as blocks but on a single line,
        and thus can only have a simple definition body.  Their grammar is

        .. code-block:: bnf

            OneLineBlock = Identifier (StringLit|Identifier)* "{" (Identifier "=" Expression)? "}" Newline;

        A one line block's *signature* is anything **before** the opening
        scope (``{``), just like multi-line blocks.

    **Attributes**
        Attributes are simple key-value pairs.  Their grammar is

        .. code-block:: bnf

            Attribute = Identifier "=" Expression Newline;

        In this case, the signature would only include the left operand of
        the assignation, labeled ``Identifier`` above.

    In Terraform, the first **Identifier** of **blocks** and
    **one line blocks** is the signature's :attr:`~sphinxcontrib_terraform.terraform.HclSignature.type` and zero (0) or
    more **labels** (:attr:`~labels`) based on the remaining **Identifiers**.
    **Attributes** have an implicit type and one (1) label.

    See also:
        `The HCL syntax`_

    .. _The HCL syntax: https://github.com/hashicorp/hcl/blob/main/hclsyntax/spec.md
    """

    @property
    def type(self) -> TerraformBlockType:
        """
        The Terraform object type (``resource``, ``data``, etc).
        """
        ...

    @property
    def labels(self) -> list[str]:
        """
        The object's labels, the amount of which depends on the :attr:`~sphinxcontrib_terraform.terraform.HclSignature.type`.
        """
        ...

    def regex(self) -> str | re.Pattern[str]:
        """
        A regex that will reliably match the right code signature in a line.

        See also:
            The :func:`~regex` implementation that covers most cases.
        """
        ...

    def __repr__(self) -> str:
        """
        A string representation of
        Returns:

        """
        ...

    def __str__(self) -> str:
        """
        A string representation of
        Returns:

        """
        ...


def regex(self: HclSignature) -> str | re.Pattern[str]:
    """
    Return a regex that matches the signature reliably within a module.

    The regex will match a line of HCL code

    *   starting with 0 or more whitespaces,
    *   followed by an identifier without quotes
        (:attr:`sphinxcontrib_terraform.terraform.HclSignature.type`),
    *   followed by 1 or more non-newline whitespaces,
    *   followed by the signature's labels
        (:attr:`sphinxcontrib_terraform.terraform.HclSignature.labels`),
        possibily between double quotes `"` and
        separated by 1 or more non-newline whitespaces,
    *   followed by 1 or more non-newline whitespaces,
    *   followed by the `{` character and
    *   ending with the newline character.

    In Terraform, signatures are unique in a given module, hence this
    implementation is only reliable when scoped within a module.

    Args:
        self:
            The HCL block signature object we want to find in HCL code.

    Returns:
        Compiled regular expression.
    """
    # Use a double negation to match non-newline whitespace characters.
    # That is
    #   - Not
    #     - one of
    #       - Non-whitespace
    #       - Carriage return character
    #       - New line character
    non_newline_whitespace = r"[^\S\r\n]"

    signature_regex_inner = rf"{non_newline_whitespace}+".join(
        [
            # the type do not have quotes
            self.type.value,
            *[
                # labels can be between double quotes
                rf"(\"{label}\"|{label})"
                for label in self.labels
            ],
            # end with the block opening bracket
            "{.*",
        ]
    )

    # Enclose with accepted leading and trailing whitespace characters
    signature_regex = rf"^\s*{signature_regex_inner}$"
    return signature_regex


def _repr(self: HclSignature) -> str:
    """
    Make a valid Python code string that create an equivalent instance.
    """
    labels_within_quotes = [f"'{label}'" for label in self.labels]
    return (
        f"{self.__class__.__name__}("
        f"'{self.type}', "
        f"{', '.join(labels_within_quotes)}"
        f")"
    )


def _str(self: HclSignature) -> str:
    return f"{'.'.join(self.labels)}"


def _eq(self: HclSignature, other: object) -> bool:
    """
    Compare signatures by block type as well as by labels.

    Signatures are tuples, which are equal when their items are.  Without this,
    a ``variable`` and an ``output`` sharing the same name would be the same
    key in a dictionary.
    """
    return type(self) is type(other) and tuple.__eq__(self, other)  # type: ignore


def _ne(self: HclSignature, other: object) -> bool:
    # ``tuple`` defines its own ``__ne__``, which does not use ``__eq__``.
    return not _eq(self, other)


def _hash(self: HclSignature) -> int:
    return hash((type(self).__name__, *self))  # type: ignore


def module_path_of_document(env: BuildEnvironment, docname: str) -> str:
    """
    Find the module a source document is located in.

    The document is in the root module of the configured source that
    contains it, or the deepest of them if they are nested.  It is in a
    submodule if a folder between the document and the root has ``*.tf``
    files.  The nearest such folder wins.

    Args:
        env: The build environment.
        docname: The name of the source document.

    Returns:
        The ``root`` or ``root/sub`` path, or an empty string if the
        document is not within any of the sources.
    """
    document = Path(env.doc2path(docname)).resolve()
    containing = [
        (name, path.resolve())
        for name, path in get_config_terraform_sources(env).items()
        if document.is_relative_to(path.resolve())
    ]
    if not containing:
        return ""
    name, root = max(containing, key=lambda item: len(item[1].parts))

    folder = document.parent
    while folder != root:
        if any(folder.glob("*.tf")):
            return f"{name}/{folder.relative_to(root).as_posix()}"
        folder = folder.parent
    return name


def make_identifier(
    signature: HclSignature, module: TerraformModule | None = None
) -> str:
    """
    Create an URL friendly identifier string from a signature.

    This notion of identifier string does not exist in Terraform per se,
    since we do factor in the definituon's module.

    The below example illustrates how the identifier is built.

    Example:
        Given the following definitions within the module "mod":

        .. code-block:: terraform

            # in submodule "mod", in any file

            resource "null_resource" "some-name" {
            }

            data "null_data" "other-name" {
            }

        The identifiers would be

        .. code-block:: text

            mod/resource-null_resource.some-name

            mod/data-null_data.other-name

        >>> resource = TerraformResourceSignature("null", "resource", "some-name")
        >>> make_identifier(resource)
        'resource-null_resource.some-name'

    Args:
        signature:
            The HCL block signature for the definition we create an identifier.
        module:
            An optional module name.

    Returns:
        URL friendly identifier.
    """
    base_identifier = f"{signature.type.value}-{'.'.join(signature.labels)}"

    if module:
        return f"{module.name}/{base_identifier}"
    else:
        return base_identifier


class TerraformBlockType(Enum):
    ACTION = "action"
    CHECK = "check"
    DATA = "data"
    VARIABLE = "variable"
    MODULE = "module"
    OUTPUT = "output"
    PROVIDER = "provider"
    REQUIREMENT = "requirement"
    RESOURCE = "resource"


LABEL_COUNTS = {
    TerraformBlockType.ACTION: 2,
    TerraformBlockType.DATA: 2,
    TerraformBlockType.RESOURCE: 2,
}
"""
The number of labels of the block types that have other than one label.
"""


class HclDefinition(NamedTuple):
    """
    Define a HCL object.

    We use this because many definitions could have identical signature
    scattered across different modules (folders).
    """

    signature: HclSignature
    """
    Identify a definition, the signature is the definition *header*.
    """

    file: Path
    """
    HCL file where this definition is found.
    """

    doc_code: CodeSpan
    """
    HCL code section where this is documented.
    """

    signature_code: CodeSpan
    """
    HCL code section where this is defined.
    """

    body_code: CodeSpan
    """
    HCL code section where this is defined.
    """

    usages: set[str]
    """
    Document name where this definition is referenced.
    """

    @property
    def code(self) -> CodeSpan:
        """
        Return where to find the whole code of this definition.

        We consider that the docstring, signature and body are contiguous.
        """
        return CodeSpan(
            self.doc_code.start_position, self.body_code.end_position
        )


class TerraformResourceSignature(NamedTuple):
    provider: str
    kind: str
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.RESOURCE

    @property
    def labels(self) -> list[str]:
        return [f"{self.provider}_{self.kind}", self.name]

    regex = regex  # Assigning methods is unsupported by type checkers

    __repr__ = _repr  # Assigning methods is unsupported by type checkers

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


class TerraformDataSignature(NamedTuple):
    provider: str
    kind: str
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.DATA

    @property
    def labels(self) -> list[str]:
        return [f"{self.provider}_{self.kind}", self.name]

    regex = (
        regex  # Assigning methods in NamedTuple is unsupported by type checkers
    )

    __repr__ = (
        _repr  # Assigning methods in NamedTuple is unsupported by type checkers
    )

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


class TerraformModuleSignature(NamedTuple):
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.MODULE

    @property
    def labels(self) -> list[str]:
        return [self.name]

    regex = regex  # Assigning methods is unsupported by type checkers

    __repr__ = _repr  # Assigning methods is unsupported by type checkers

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


class TerraformVariableSignature(NamedTuple):
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.VARIABLE

    @property
    def labels(self) -> list[str]:
        return [self.name]

    regex = regex  # Assigning methods is unsupported by type checkers

    __repr__ = _repr  # Assigning methods is unsupported by type checkers

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


class TerraformOutputSignature(NamedTuple):
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.OUTPUT

    @property
    def labels(self) -> list[str]:
        return [self.name]

    regex = regex  # Assigning methods is unsupported by type checkers

    __repr__ = _repr  # Assigning methods is unsupported by type checkers

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


class TerraformActionSignature(NamedTuple):
    provider: str
    kind: str
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.ACTION

    @property
    def labels(self) -> list[str]:
        return [f"{self.provider}_{self.kind}", self.name]

    regex = regex  # Assigning methods is unsupported by type checkers

    __repr__ = _repr  # Assigning methods is unsupported by type checkers

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


class TerraformCheckSignature(NamedTuple):
    name: str

    @property
    def type(self) -> TerraformBlockType:
        return TerraformBlockType.CHECK

    @property
    def labels(self) -> list[str]:
        return [self.name]

    regex = regex  # Assigning methods is unsupported by type checkers

    __repr__ = _repr  # Assigning methods is unsupported by type checkers

    __str__ = _str  # Assigning methods is unsupported by type checkers

    __eq__ = _eq  # Assigning methods is unsupported by type checkers

    __ne__ = _ne  # Assigning methods is unsupported by type checkers

    __hash__ = _hash  # Assigning methods is unsupported by type checkers


_TerraformStore = TypeVar("_TerraformStore", bound="TerraformStore")


class TerraformStore:
    def __init__(self, data: dict[Any, Any]) -> None:
        """
        Private constructor. Use :meth:`~from_build_env` instead.

        Args:
            data: Existing data, probably read from cache.
        """
        self.data: dict[TerraformModule, ModuleData] = data

    @classmethod
    def initial_data(cls: type[_TerraformStore]) -> dict[Any, Any]:
        return defaultdict(ModuleData.new)

    def register(
        self,
        module: TerraformModule,
        signature: HclSignature,
        docname: str,
    ) -> HclDefinition:
        """
        Register a definition signature for a given module.

        This signals that a definition is documented. It makes sure we know
        about this HCL definition within the local cache, then registers
        the docname in its know documentation usages.

        Args:
            module:
                The module where this definition is found.  Multiple
                definitions should be unique within a module.
            signature:
                A signature identifies a definition.
            docname:
                The document where this signature is documented.

        Raises:
            sphinxcontrib_terraform.SphinxTerraformError: No definition could
                be found matching the signature within this module.

        Returns:
            The registered definition.
        """
        hcl_definition = self.data[module].find_definition(module, signature)
        hcl_definition.usages.add(docname)
        return hcl_definition

    def purge_usage(self, usage_source: str) -> None:  # noqa
        for module in self.data.values():
            if not isinstance(module, TerraformModule):
                continue
            for signature in self.data[module].definitions.keys():
                entry = self.data[module].definitions[signature]
                if usage_source in entry.usages:
                    entry.usages.remove(usage_source)
                if not entry.usages:
                    del self.data[module].definitions[signature]

    def get_code(self, tf_file: Path) -> list[str]:
        module = self.get_module(tf_file)
        return self.data[module].get_code(tf_file)

    def get_module(self, tf_file: Path) -> TerraformModule:
        module_path = tf_file.parent
        for module in self.data:
            if module.path == module_path:
                return module
        else:
            raise SphinxTerraformError(f"No module found at '{module_path}'.")

    def get_definitions(
        self,
        module: TerraformModule | None = None,
        tf_file: Path | None = None,
    ) -> dict[HclSignature, HclDefinition]:
        module = self.get_module(tf_file) if tf_file else module

        def gen_definitions(
            module: TerraformModule | None,
        ) -> Iterator[tuple[HclSignature, HclDefinition]]:
            if module:
                yield from self.data[module].definitions.items()
            else:
                for module in self.data:
                    yield from self.data[module].definitions.items()

        def condition(entry: HclDefinition) -> bool:
            return entry.file == tf_file if tf_file else True

        return {
            signature: definition
            for signature, definition in gen_definitions(module)
            if condition(definition)
        }

    def get_module_files(self) -> list[tuple[TerraformModule, Path]]:
        return sorted(
            [
                (module, filepath)
                for module in self.data
                for filepath in self.data[module].get_documented_files()
            ]
        )

    def get_documented_files(
        self, module: TerraformModule | None = None
    ) -> set[Path]:
        def gen_files() -> Iterator[Path]:
            if module:
                yield from self.data[module].get_documented_files()
            else:
                for module_data in self.data.values():
                    yield from module_data.get_documented_files()

        return set(tf_file for tf_file in gen_files())

    def get_documentation(self, definition: HclDefinition) -> list[str]:
        start_line = definition.doc_code.start_position.line
        end_line = definition.doc_code.end_position.line

        code_with_doc = self.get_code(definition.file)[start_line:end_line]

        documentation = extract_docstring_from_comment(code_with_doc)
        return documentation


_ModuleData = TypeVar("_ModuleData", bound="ModuleData")


class ModuleData(NamedTuple):
    """
    What we store in the build environment for a given Terraform module.

    Here is a JSON-like representation:

    .. code-block:: text

        {
            code: {
                Path: [
                    # lines of code
                ]
            },
            definitions: {
                HclBlockSignature: HclSignatureDefinition
            }
        }
    """

    code: dict[Path, list[str]]
    """
    Cache of raw HCL code indexed by file path.
    """

    definitions: dict[HclSignature, HclDefinition]
    """
    Found block definitions indexed by their signature.
    """

    mtimes: dict[Path, float]
    """
    Modification time of the files when they were put in the code cache.
    """

    @classmethod
    def new(cls: type[_ModuleData]) -> _ModuleData:
        return cls(defaultdict(list), dict(), dict())

    def find_definition(
        self, module: TerraformModule, signature: HclSignature
    ) -> HclDefinition:
        """
        Look for a Terraform definition in all HCL files of a module.

        We use an internal cache that is pickled with the Sphinx environment.
        If the cache misses, we parse the code to find the definition.

        Args:
            signature:
                A signature identifies a definition.

        Raises:
            sphinxcontrib_terraform.SphinxTerraformError: No definition could
                be found matching the signature within this module.

        Returns:
            The found definition.
        """
        log.debug(f"Looking for definition of {repr(signature)}.")
        try:
            hcl_definition = self.definitions[signature]
            log.debug(f"Found definition of {repr(signature)} in cache.")
        except KeyError:
            for tf_file in module.path.glob("*.tf"):
                hcl_definition = self._find_definition(signature, tf_file)
                if not hcl_definition:
                    continue
                log.debug(f"Caching definition of {repr(signature)}.")
                self.definitions[signature] = hcl_definition
                return hcl_definition
            else:
                raise SphinxTerraformError(
                    f"Definition not found for {repr(signature)} in module {module}."
                )
        return hcl_definition

    def get_definitions(
        self, tf_file: Path | None = None
    ) -> dict[HclSignature, HclDefinition]:
        """
        Make a mapping of known HCL definitions.

        Args:
            tf_file:
                Optionally filter for a specific file.

        Returns:
            The returned dictionary is created on each call, thus removing
            items from it won't remove them from this store.
        """

        def condition(entry: HclDefinition) -> bool:
            return entry.file == tf_file if tf_file else True

        return {
            signature: entry
            for signature, entry in self.definitions.items()
            if condition(entry)
        }

    def get_documentation(self, signature: HclSignature) -> list[str]:
        definition = self.definitions[signature]

        start_line = definition.doc_code.start_position.line
        end_line = definition.doc_code.end_position.line
        code_with_doc = self.get_code(definition.file)[start_line:end_line]

        documentation = extract_docstring_from_comment(code_with_doc)
        return documentation

    def get_code(self, tf_file: Path) -> list[str]:
        mtime = tf_file.stat().st_mtime
        if tf_file not in self.code or self.mtimes.get(tf_file) != mtime:
            log.debug(f"Putting code from {tf_file} in cache.")
            self.code[tf_file] = tf_file.read_text().splitlines()
            self.mtimes[tf_file] = mtime
        raw_code = self.code[tf_file]
        return raw_code

    def list_blocks(
        self, module: TerraformModule, block_type: TerraformBlockType
    ) -> dict[str, bool]:
        """
        List the top level blocks of a given type found in a module.

        Args:
            module: The module to look into.
            block_type: The type of block to look for.

        Returns:
            Whether the block is documented, indexed by the block name, in
            alphabetical order.
        """
        label = r'(?:"(?P<{0}>[\w-]+)"|(?P<{0}_bare>[\w-]+))'
        label_count = LABEL_COUNTS.get(block_type, 1)
        labels = r"\s+".join(label.format(f"l{i}") for i in range(label_count))
        pattern = re.compile(rf"^\s*{block_type.value}\s+{labels}\s*{{")
        found: dict[str, bool] = {}
        for tf_file in sorted(module.path.glob("*.tf")):
            lines = self.get_code(tf_file)
            for line_number in _top_level_line_numbers(lines):
                match = pattern.match(lines[line_number])
                if match:
                    name = ".".join(
                        match.group(f"l{i}") or match.group(f"l{i}_bare")
                        for i in range(label_count)
                    )
                    found[name] = self._is_documented(lines, line_number)
        return dict(sorted(found.items()))

    def _is_documented(self, lines: list[str], line_number: int) -> bool:
        line = lines[line_number]
        signature_code = CodeSpan(
            CodePosition(line_number, len(line) - len(line.lstrip())),
            CodePosition(line_number, len(line.rstrip())),
        )
        doc_code, _, _ = self._find_whole_definition_code(signature_code, lines)
        comment = lines[
            doc_code.start_position.line : doc_code.end_position.line
        ]
        return bool(extract_docstring_from_comment(comment))

    def get_documented_files(self) -> set[Path]:
        return set(entry.file for entry in self.definitions.values())

    def _find_definition(
        self, signature: HclSignature, tf_file: Path
    ) -> HclDefinition | None:
        log.debug(f"Looking for definition of {repr(signature)} in files.")
        raw_code = self.get_code(tf_file)
        log.debug(f"Looking for definition of {repr(signature)} in {tf_file}.")
        found_code = self._find_definition_code(signature, raw_code)
        if not found_code:
            return None

        doc_code, signature_code, body_code = found_code
        log.debug(f"Found definition of {repr(signature)} in code.")
        hcl_definition = HclDefinition(
            signature,
            tf_file,
            doc_code,
            signature_code,
            body_code,
            set(),
        )
        return hcl_definition

    def _find_definition_code(
        self, signature: HclSignature, lines: list[str]
    ) -> tuple[CodeSpan, CodeSpan, CodeSpan] | None:
        signature_code = self._lookup_signature(signature, lines)

        if not signature_code:
            return None

        return self._find_whole_definition_code(signature_code, lines)

    def _find_whole_definition_code(
        self, signature_code: CodeSpan, lines: list[str]
    ) -> tuple[CodeSpan, CodeSpan, CodeSpan]:
        # We found the signature, now let's try to climb up to the
        # last signature in order to find include a comment
        log.debug("Looking for beginning of definition, including comment.")
        begining_line = self._find_begining_of_documented_code(
            signature_code.start_position.line, lines
        )
        doc_code = CodeSpan(
            CodePosition(begining_line, 0),
            CodePosition(
                signature_code.start_position.line,
                signature_code.start_position.column,
            ),
        )
        log.debug(f"Found beginning of definition on line {begining_line}.")
        log.debug("Looking for definition body.")
        end_position = self._find_end_of_block(
            signature_code.start_position.line, lines
        )
        body_code = CodeSpan(
            CodePosition(
                signature_code.end_position.line,
                signature_code.end_position.column,
            ),
            end_position,
        )
        log.debug(f"Definition body ends on line {end_position.line}.")
        return doc_code, signature_code, body_code

    def _lookup_signature(
        self, signature: HclSignature, lines: list[str]
    ) -> CodeSpan | None:
        signature_regex = signature.regex()
        for i, line_of_code in enumerate(lines):
            if re.match(signature_regex, line_of_code):
                log.debug(f"Found signature on line {i}.")
                signature_code = CodeSpan(
                    CodePosition(
                        i, len(line_of_code) - len(line_of_code.lstrip())
                    ),
                    CodePosition(i, len(line_of_code.rstrip())),
                )
                return signature_code
        else:
            # We could not find 'signature' in this code.
            return None

    def _find_begining_of_documented_code(
        self, start_line: int, lines: list[str]
    ) -> int:
        inspected_line = start_line - 1
        within_multiline_comment = False
        while inspected_line > 0:
            current_line = lines[inspected_line].strip()
            if current_line.startswith("*/"):
                log.debug(
                    f"Found the end of a multiline comment on line {inspected_line}."
                )
                within_multiline_comment = True
                inspected_line -= 1
                continue
            if within_multiline_comment and current_line.startswith("/*"):
                # we found the begining of a '/* ... */' comment.
                # That marks the start of the docstring, thus the end of
                # this search.
                log.debug(
                    f"Found the beginning of a multiline comment on line {inspected_line}."
                )
                return inspected_line
            if (
                current_line.startswith("#")
                or current_line.startswith("//")
                or within_multiline_comment
            ):
                # We found a single line comment.
                # Continue upward
                log.debug(
                    f"Found a single line comment on line {inspected_line}."
                )
                inspected_line -= 1
                continue
            # We found something else:
            # - empty line
            # - something that is not a comment
            log.debug(f"Found a non-comment line on line {inspected_line}.")
            return inspected_line + 1
        # We got to the top of the file. That's ok.
        log.debug("Went up to start of file.")
        return 0

    def _find_end_of_block(
        self, start_line: int, all_lines: list[str]
    ) -> CodePosition:
        """
        Find where the block opened on or after ``start_line`` is closed.

        Braces within strings and comments are ignored.  The block may be
        opened and closed on the same line.

        Returns:
            The position right after the closing brace.
        """
        depth = 0
        state: tuple[str, ...] = ()

        for line_number in range(start_line, len(all_lines)):
            braces, state = _code_braces(all_lines[line_number], state)
            for column, brace in braces:
                depth += 1 if brace == "{" else -1
                if depth == 0:
                    return CodePosition(line_number, column + 1)

        raise SphinxTerraformError(
            f"Found end of file when expecting closing scope opened on "
            f"line {start_line}"
        )


def _top_level_line_numbers(lines: list[str]) -> Iterator[int]:
    """
    Yield the numbers of the lines that start outside of any block or comment.

    Example:
        >>> list(_top_level_line_numbers(["a {", "  b {}", "}", "c {}"]))
        [0, 3]
    """
    depth = 0
    state: tuple[str, ...] = ()
    for line_number, line in enumerate(lines):
        if depth == 0 and not state:
            yield line_number
        braces, state = _code_braces(line, state)
        depth += sum(1 if brace == "{" else -1 for _, brace in braces)


_HEREDOC = re.compile(r"<<-?\s*(?P<id>[A-Za-z_][\w-]*)")


def _code_braces(  # noqa: C901
    line: str, state: tuple[str, ...] = ()
) -> tuple[list[tuple[int, str]], tuple[str, ...]]:
    """
    List the curly braces of a line that are actual code.

    Braces in strings, string interpolations (``${...}``), heredocs and in
    ``#``, ``//`` and ``/* */`` comments are skipped.  Strings with an
    interpolation, and so the braces, can span several lines.

    Args:
        line: The line of HCL code.
        state:
            What the line starts within, outermost first.  The entries are
            ``/*`` for a comment, ``"`` for a string, ``${`` for an
            interpolation, ``{`` for a brace within an interpolation and
            ``<<ID`` for a heredoc.  An empty state is plain code.

    Returns:
        The ``(column, brace)`` pairs, and the state at the end of the line.

    Example:
        >>> _code_braces('a "x}" {} # }')
        ([(7, '{'), (8, '}')], ())
        >>> _code_braces('/* { */ {')
        ([(8, '{')], ())
        >>> _code_braces('{ /* }')
        ([(0, '{')], ('/*',))
        >>> _code_braces('x = "a ${f([')
        ([], ('"', '${'))
        >>> _code_braces('])}" }', ('"', '${'))
        ([(5, '}')], ())
        >>> _code_braces('x = <<EOT')
        ([], ('<<EOT',))
        >>> _code_braces('{ }', ('<<EOT',))
        ([], ('<<EOT',))
        >>> _code_braces('  EOT', ('<<EOT',))
        ([], ())
    """
    stack = list(state)
    braces: list[tuple[int, str]] = []
    heredocs: list[str] = []

    if stack and stack[-1].startswith("<<"):
        if line.strip() == stack[-1][2:]:
            stack.pop()
        return braces, tuple(stack)

    i = 0
    while i < len(line):
        char = line[i]
        pair = line[i : i + 2]
        top = stack[-1] if stack else ""
        if top == "/*":
            if pair == "*/":
                stack.pop()
                i += 1
        elif top == '"':
            if char == "\\" or line[i : i + 3] in ("$${", "%%{"):
                i += 2 if char != "\\" else 1
            elif char == '"':
                stack.pop()
            elif pair in ("${", "%{"):
                stack.append("${")
                i += 1
        elif char == '"':
            stack.append('"')
        elif char == "#" or pair == "//":
            break
        elif pair == "/*":
            stack.append("/*")
            i += 1
        elif heredoc := _HEREDOC.match(line, i):
            heredocs.append(f"<<{heredoc['id']}")
            i = heredoc.end() - 1
        elif char == "{":
            if stack:
                stack.append("{")
            else:
                braces.append((i, char))
        elif char == "}":
            if stack:
                stack.pop()
            else:
                braces.append((i, char))
        i += 1

    # Strings do not continue on the next line, except through interpolations.
    while stack and stack[-1] == '"':
        stack.pop()
    stack.extend(heredocs)
    return braces, tuple(stack)


def extract_docstring_from_comment(  # noqa
    code_with_doc: list[str],
) -> list[str]:
    found_some_docs = False
    absolute_doc_indent = 0
    documentation = []
    for line in code_with_doc:
        if not found_some_docs:
            match = re.match(r"^[/\*\s#]* (?P<content>\S+.*)", line)
            if not match:
                continue
            content = match.group("content")
            absolute_doc_indent = len(line) - len(content)
            found_some_docs = True
        else:
            content = line[absolute_doc_indent:]
        if content and re.match(r"^[/\*\s#]+$", content):
            content = None

        if content is not None:
            documentation.append(content)
    return documentation

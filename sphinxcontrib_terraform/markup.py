from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from typing import (
    Any,
    ClassVar,
    NamedTuple,
    TypedDict,
    TypeVar,
    cast,
)

import sphinx.parsers
from docutils import nodes, utils
from docutils.nodes import Element, Node, system_message
from docutils.parsers.rst import directives
from docutils.statemachine import StringList
from sphinx import addnodes
from sphinx.addnodes import desc_signature
from sphinx.application import Sphinx
from sphinx.builders import Builder
from sphinx.directives import ObjectDescription
from sphinx.domains import Domain, Index, IndexEntry, ObjType
from sphinx.environment import BuildEnvironment
from sphinx.roles import XRefRole
from sphinx.util.docutils import SphinxDirective
from sphinx.util.logging import getLogger
from sphinx.util.nodes import make_refnode
from sphinx.util.typing import OptionSpec

from sphinxcontrib_terraform import (
    UNDOC_MEMBERS_MODES,
    SphinxTerraformError,
    get_config_terraform_comment_markup,
    get_config_terraform_exclude_members,
    get_config_terraform_outputs_dedup_variables,
    get_config_terraform_private_members,
    get_config_terraform_undoc_members,
    get_env,
)
from sphinxcontrib_terraform.i18n import t_
from sphinxcontrib_terraform.sphinxapi import (
    SphinxDomainObjectDescription,
    SphinxGeneralIndexEntry,
)
from sphinxcontrib_terraform.terraform import (
    HclDefinition,
    HclSignature,
    ModuleData,
    TerraformActionSignature,
    TerraformBlockType,
    TerraformCheckSignature,
    TerraformDataSignature,
    TerraformModule,
    TerraformModuleSignature,
    TerraformOutputSignature,
    TerraformResourceSignature,
    TerraformStore,
    TerraformVariableSignature,
    make_identifier,
    module_path_of_document,
)

log = getLogger(__name__)

T = TypeVar("T", bound=str)


class _CommentRSTParser(sphinx.parsers.RSTParser):
    """
    The Sphinx reST parser, for parsing the comments of a single definition.

    The stock parser adds ``rst_prolog`` and ``rst_epilog`` to what it parses
    and needs the Sphinx application (deprecated) to read them.  These belong
    to whole documents, not to comments embedded in them.
    """

    def decorate(self, content: StringList) -> None:
        pass


def parser_for_markup(markup_language_id: str) -> type[sphinx.parsers.Parser]:
    markup_language_id = markup_language_id.lower()
    if markup_language_id in ("md", "myst", "markdown"):
        try:
            from myst_parser.parsers.sphinx_ import MystParser

            return MystParser
        except ImportError as e:
            raise SphinxTerraformError(
                "In order to use Markdown in Terraform comments, "
                "you need the MyST parser. "
                "Install Sphinxcontrib-Terraform with the 'markdown' extra by "
                "issuing the 'pip install sphinxcontrib-terraform[markdown]' command. "
                "Then, enable it in your extensions.  "
                "See https://myst-parser.readthedocs.io/ for details"
            ) from e
    return _CommentRSTParser


CURRENT_MODULE_KEY = "tf:module"


def get_current_module(env: BuildEnvironment) -> str:
    """
    The module that directives and roles without a module refer to.

    This is the ``tf:currentmodule`` of the document.  A bare
    ``tf:currentmodule`` makes it empty.  Without the directive it is the
    module the document is located in, if any.
    """
    if CURRENT_MODULE_KEY in env.ref_context:
        return env.ref_context[CURRENT_MODULE_KEY]
    return module_path_of_document(env, env.docname)


# Cross-reference target: ``[module/][type-]name``.
# Module segments may contain the same characters as a name (``-``, ``.``).
_TARGET_PATTERN = re.compile(
    r"^(?P<module>([\w.-]+/)*)((?P<type>[a-z]+)-)?"
    r"(?P<name>(([\w-]+)(\.([\w-]+))*)?)$"
)


class TerraformCurrentModule(SphinxDirective):
    """
    Set the module used by the following Terraform directives in this file.

    The argument is a ``/`` separated path: ``root`` or ``root/sub``.  The
    root name can be left out when only one source is configured. An empty
    argument sets no module at all, and turns off the module detected from
    where the document is located.
    """

    has_content = False
    required_arguments = 0
    optional_arguments = 1
    final_argument_whitespace = False

    def run(self) -> list[Node]:
        if self.arguments and self.arguments[0].strip("/"):
            self.env.ref_context[CURRENT_MODULE_KEY] = self.arguments[0].strip(
                "/"
            )
        else:
            self.env.ref_context[CURRENT_MODULE_KEY] = ""
        return []


def _name_list(argument: str | None) -> list[str]:
    return [
        name.strip() for name in (argument or "").split(",") if name.strip()
    ]


def _undoc_members_option(argument: str | None) -> str:
    """
    Convert the optional argument of ``:undoc-members:``.

    ``none`` leaves the undocumented members out, whatever the configured
    default is.

    Example:
        >>> _undoc_members_option(None)
        'silent'
        >>> _undoc_members_option(" Warning ")
        'warning'
        >>> _undoc_members_option("none")
        'none'
        >>> _undoc_members_option("nope")
        Traceback (most recent call last):
            ...
        ValueError: must be one of: silent, warning, error, none
    """
    mode = (argument or "silent").strip().lower()
    if mode not in (*UNDOC_MEMBERS_MODES, "none"):
        raise ValueError(
            "must be one of: " + ", ".join((*UNDOC_MEMBERS_MODES, "none"))
        )
    return mode


def _boolean_option(argument: str | None) -> bool:
    """
    Convert the optional argument of a flag that can also be turned off.

    Example:
        >>> _boolean_option(None)
        True
        >>> _boolean_option("Yes")
        True
        >>> _boolean_option("false")
        False
        >>> _boolean_option("maybe")
        Traceback (most recent call last):
            ...
        ValueError: must be one of: true, false
    """
    value = (argument or "true").strip().lower()
    if value in ("true", "yes", "on"):
        return True
    if value in ("false", "no", "off"):
        return False
    raise ValueError("must be one of: true, false")


class TerraformAutoBlocks(SphinxDirective):
    """
    Document the blocks of one type of a module, in alphabetical order.

    The argument is the module path, like for ``:module:``.  It can be left
    out when ``tf:currentmodule`` is set or only one source is configured.
    """

    block_type: ClassVar[TerraformBlockType]

    has_content = False
    required_arguments = 0
    optional_arguments = 1
    final_argument_whitespace = False
    option_spec: OptionSpec = {
        "members": directives.unchanged,
        "exclude-members": directives.unchanged,
        "undoc-members": _undoc_members_option,
        "private-members": _boolean_option,
        "no-index": directives.flag,
        "no-index-entry": directives.flag,
    }

    def run(self) -> list[Node]:
        path = (self.arguments or [""])[0].strip("/")
        path = path or get_current_module(self.env)
        module = TerraformModule.from_module_path(self.env, path)

        module_data = TerraformDomain.get_instance(self.env).store.data[module]
        blocks = module_data.list_blocks(module, self.block_type)
        for tf_file in sorted(module.path.glob("*.tf")):
            self.env.note_dependency(str(tf_file))

        names = self._select(blocks, self._skipped(module_data, module))
        directive = f".. tf:{self.block_type.value}::"
        flags = [
            flag
            for flag in ("no-index", "no-index-entry")
            if flag in self.options
        ]
        content = StringList(
            [
                line
                for name in names
                for line in (
                    f"{directive} {name}",
                    f"    :module: {module.fullname}",
                    *(f"    :{flag}:" for flag in flags),
                    "",
                )
            ],
            source=self.get_source_info()[0],
        )
        node = nodes.Element()
        self.state.nested_parse(content, self.content_offset, node)
        return node.children

    def _skipped(
        self, module_data: ModuleData, module: TerraformModule
    ) -> set[str]:
        """
        Names to leave out because of directive specific options.
        """
        return set()

    def _select(self, blocks: dict[str, bool], skipped: set[str]) -> list[str]:
        members = _name_list(self.options.get("members"))
        excluded = _name_list(self.options.get("exclude-members"))
        # Names from the configuration yield to an explicit ``:members:``.
        excluded_by_config = get_config_terraform_exclude_members(self.env)
        undoc = self._undoc_members_mode()
        private = self.options.get(
            "private-members", get_config_terraform_private_members(self.env)
        )
        for option, names in (
            ("members", members),
            ("exclude-members", excluded),
        ):
            for name in names:
                if name not in blocks:
                    log.warning(
                        f"Unknown {self.block_type.value} '{name}' "
                        f"in the :{option}: option.",
                        location=self.get_location(),
                        type="tf",
                        subtype=f"auto{self.block_type.value}",
                    )
        selected = [
            name
            for name, documented in blocks.items()
            if (not members or name in members)
            and name not in excluded
            and (name in members or name not in excluded_by_config)
            and (name in members or private or not name.startswith("_"))
            and name not in skipped
            and (documented or undoc)
        ]
        self._report_undocumented(
            [name for name in selected if not blocks[name]], undoc
        )
        return selected

    def _undoc_members_mode(self) -> str | None:
        """
        The mode for undocumented members, or ``None`` to leave them out.
        """
        if "undoc-members" in self.options:
            mode = self.options["undoc-members"]
            return None if mode == "none" else mode
        return get_config_terraform_undoc_members(self.env)

    def _report_undocumented(self, names: list[str], mode: str | None) -> None:
        """
        Report the undocumented members that are included.

        Args:
            names: The included members that have no documentation.
            mode: The value of the ``:undoc-members:`` option.

        Raises:
            sphinxcontrib_terraform.SphinxTerraformError: The mode is
                ``error`` and there are undocumented members.
        """
        kind = self.block_type.value
        if mode == "error" and names:
            raise SphinxTerraformError(
                f"{self.get_location()}: Undocumented {kind} "
                f"{', '.join(repr(name) for name in names)}."
            )
        if mode == "warning":
            for name in names:
                log.warning(
                    f"Undocumented {kind} '{name}'.",
                    location=self.get_location(),
                    type="tf",
                    subtype="undocumented",
                )


class TerraformAutoResource(TerraformAutoBlocks):
    """
    Document the resources of a module, in alphabetical order.
    """

    block_type = TerraformBlockType.RESOURCE


class TerraformAutoData(TerraformAutoBlocks):
    """
    Document the data sources of a module, in alphabetical order.
    """

    block_type = TerraformBlockType.DATA


class TerraformAutoCheck(TerraformAutoBlocks):
    """
    Document the checks of a module, in alphabetical order.
    """

    block_type = TerraformBlockType.CHECK


class TerraformAutoAction(TerraformAutoBlocks):
    """
    Document the actions of a module, in alphabetical order.
    """

    block_type = TerraformBlockType.ACTION


class TerraformAutoVariable(TerraformAutoBlocks):
    """
    Document the variables of a module, in alphabetical order.
    """

    block_type = TerraformBlockType.VARIABLE


class TerraformAutoOutput(TerraformAutoBlocks):
    """
    Document the outputs of a module, in alphabetical order.
    """

    block_type = TerraformBlockType.OUTPUT
    option_spec: OptionSpec = {
        **TerraformAutoBlocks.option_spec,
        "dedup-variables": _boolean_option,
    }

    def _skipped(
        self, module_data: ModuleData, module: TerraformModule
    ) -> set[str]:
        enabled = self.options.get(
            "dedup-variables",
            get_config_terraform_outputs_dedup_variables(self.env),
        )
        if not enabled:
            return set()
        return set(module_data.list_blocks(module, TerraformBlockType.VARIABLE))


class TerraformObjectDirective(ObjectDescription[str]):
    option_spec: ClassVar[OptionSpec] = {
        "no-index": directives.flag,
        "no-index-entry": directives.flag,
        "noindex": directives.flag,  # Sphinx < 7.2 spelling
        "noindexentry": directives.flag,  # Sphinx < 7.2 spelling
        "rootmodule": directives.unchanged,
        "module": directives.unchanged,
        "markup": directives.unchanged,
    }

    allow_nesting = False

    @property
    def _domain(self) -> TerraformDomain:
        return TerraformDomain.get_instance(self.env)

    @property
    def _no_index(self) -> bool:
        return "no-index" in self.options or "noindex" in self.options

    @property
    def _no_index_entry(self) -> bool:
        return (
            "no-index-entry" in self.options or "noindexentry" in self.options
        )

    @property
    def module(self) -> TerraformModule:
        if hasattr(self, "_hcl_mod"):
            return getattr(self, "_hcl_mod")

        root_module = self.options.get("rootmodule", None)
        module = self.options.get("module", "")

        if root_module is None:
            # ``:module:`` may be a combined ``root/sub`` path, and falls back
            # on the ``tf:currentmodule`` directive.
            module = module or get_current_module(self.env)
            return TerraformModule.from_module_path(self.env, module)

        return TerraformModule.from_module_parts(self.env, root_module, module)

    @property
    def hcl_sig(self) -> HclSignature | None:
        if hasattr(self, "_hcl_sig"):
            return getattr(self, "_hcl_sig")
        return None

    @property
    def hcl_def(self) -> HclDefinition | None:
        if hasattr(self, "_hcl_def"):
            return getattr(self, "_hcl_def")
        return None

    @property
    def terraform_block_type(self) -> TerraformBlockType:
        possible_prefix = f"{self.domain}:"
        if self.name.startswith(possible_prefix):
            block_type_name = self.name[len(possible_prefix) :]
        else:
            block_type_name = self.name

        return TerraformBlockType(block_type_name)

    def parse_signature(self, signature: str) -> HclSignature:
        log.debug(f"Parsing signature '{signature}'.")
        block_type = self.terraform_block_type
        log.debug(f"Looking for signature parser for '{block_type.value}'.")

        stripped = signature.strip()
        if "/" in stripped:
            module_path, stripped = stripped.rsplit("/", maxsplit=1)
            self._hcl_mod = TerraformModule.from_module_path(
                self.env, module_path
            )

        parser = self._get_directive_signature_parser(block_type)
        parsed = parser(stripped)
        return parsed

    def _get_directive_signature_parser(
        self, block_type: TerraformBlockType
    ) -> Callable[[str], HclSignature]:
        parser = cast(
            Callable[[str], HclSignature],
            getattr(self, f"_parse_{block_type.value}_signature"),
        )
        return parser

    def _parse_resource_signature(self, signature: str) -> HclSignature:
        provider_kind, name = signature.split(".", maxsplit=1)
        provider, kind = provider_kind.split("_", maxsplit=1)
        return TerraformResourceSignature(
            provider, kind, name
        )  # Method assignation to NamedTuple messes with the type checker

    def _parse_action_signature(self, signature: str) -> HclSignature:
        provider_kind, name = signature.split(".", maxsplit=1)
        provider, kind = provider_kind.split("_", maxsplit=1)
        return TerraformActionSignature(
            provider, kind, name
        )  # Method assignation to NamedTuple messes with the type checker

    def _parse_check_signature(self, signature: str) -> HclSignature:
        return TerraformCheckSignature(
            signature
        )  # Method assignation to NamedTuple messes with the type checker

    def _parse_data_signature(self, signature: str) -> HclSignature:
        provider_kind, name = signature.split(".", maxsplit=1)
        provider, kind = provider_kind.split("_", maxsplit=1)
        return TerraformDataSignature(
            provider, kind, name
        )  # Method assignation to NamedTuple messes with the type checker

    def _parse_module_signature(self, signature: str) -> HclSignature:
        return TerraformModuleSignature(
            signature
        )  # Method assignation to NamedTuple messes with the type checker

    def _parse_output_signature(self, signature: str) -> HclSignature:
        return TerraformOutputSignature(
            signature
        )  # Method assignation to NamedTuple messes with the type checker

    def _parse_variable_signature(self, signature: str) -> HclSignature:
        return TerraformVariableSignature(
            signature
        )  # Method assignation to NamedTuple messes with the type checker

    def make_signature_nodes(self, parsed_sig: HclSignature) -> list[Node]:
        """
        Make nice but semantic nodes for the HCL block signature.

        A HCL block signature is made of one type identifier followed by
        a number of label identifiers. The amount of label identifiers is
        specified and fixed for a given type identifier.  For instance,
        a Terraform ``resource`` has always 2 label identifiers, like so:

        .. code-block:: tf

            resource "google_storage_bucket" "some-bucket" {
                # body of the block definition
                # ...
            }

        Args:
            parsed_sig:
                At this point, the signature has already been parsed and
                we simply use it to generate the correct nodes.

        Returns:
            A list of nodes to append to the signature node.
        """
        signature_nodes: list[Node] = []

        # start with the Terraform definition block type (resource, data...)
        signature_nodes.append(
            addnodes.desc_annotation(
                rawsource=parsed_sig.type.value, text=parsed_sig.type.value
            )
        )

        if parsed_sig.labels:
            first_label, *other_labels = parsed_sig.labels
            signature_nodes.append(addnodes.desc_sig_space())
            signature_nodes.append(
                addnodes.desc_name(rawsource=first_label, text=first_label)
            )

            for label in other_labels:
                signature_nodes.append(addnodes.desc_sig_literal_char(".", "."))
                signature_nodes.append(
                    addnodes.desc_name(rawsource=label, text=label)
                )

        return signature_nodes

    def handle_signature(self, sig: str, signode: desc_signature) -> str:
        hcl_sig = self.parse_signature(sig)
        hcl_def = self._domain.register(
            self.module, hcl_sig, index=not self._no_index
        )
        self.env.note_dependency(str(hcl_def.file))
        self._hcl_sig = hcl_sig
        self._hcl_def = hcl_def

        signode["module"] = self.module
        signode["signature"] = hcl_sig
        signode["definition"] = hcl_def
        signode["indexed"] = not self._no_index

        signature_nodes = self.make_signature_nodes(hcl_sig)
        signode.extend(signature_nodes)

        return make_identifier(hcl_sig, self.module)

    def add_target_and_index(
        self, name: T, sig: str, signode: desc_signature
    ) -> None:
        """
        Add cross-reference IDs and entries to self.indexnode, if applicable.

        This method will add this signature name to the general index.

        Args:
            name:
                The identifier of this signature as returned by
                :meth:`~handle_signature`.
            sig:
                One signature string, which is the object name we are indexing.
            signode:
                The signature document node. It acts like the `term` part
                of a glossary entry.
        """
        if self._no_index:
            return

        # We include our unique identifier in the signature's ids, which
        # in turn can be used to render HTML and "id" attribute.
        signode["ids"].append(name)

        if self._no_index_entry:
            return

        signature = self._hcl_sig

        generalindex_entry = SphinxGeneralIndexEntry(
            entrytype="single",
            entryname=str(signature),
            targetid=name,
            mainname=str(signature),
            key=None,
        )
        inode = addnodes.index(entries=[generalindex_entry])
        self.indexnode.append(inode)

    def transform_content(self, content_node: addnodes.desc_content) -> None:
        hcl_def = self._hcl_def

        code = self._domain.store.get_documentation(hcl_def)

        for line in code:
            log.debug(line)

        # References in the comment are relative to the definition's own
        # module, no matter where the definition is documented.
        ref_context = self.env.ref_context
        previous = ref_context.get(CURRENT_MODULE_KEY)
        ref_context[CURRENT_MODULE_KEY] = self.module.fullname
        try:
            comment_nodes = self._parse_terraform_comment(hcl_def)
        finally:
            if previous is None:
                ref_context.pop(CURRENT_MODULE_KEY, None)
            else:
                ref_context[CURRENT_MODULE_KEY] = previous
        content_node.extend(comment_nodes)

    def _local_code_url(self, hcl_def: HclDefinition) -> str:
        return f"{hcl_def.file}#L{hcl_def.doc_code.start_position.line}-L{hcl_def.doc_code.end_position.line}"

    def _parse_comment_with_external_parser(
        self, hcl_def: HclDefinition, markup_id: str
    ) -> list[Node]:
        parser_class = parser_for_markup(markup_id)
        parser = parser_class()
        document = utils.new_document(
            self._local_code_url(hcl_def), self.state.document.settings
        )

        code = self._domain.store.get_documentation(hcl_def)

        parser.parse("\n".join(code), document)
        return document.children

    def _parse_comment_with_current_parser(
        self, hcl_def: HclDefinition
    ) -> list[Node]:
        document = utils.new_document(
            self._local_code_url(hcl_def), self.state.document.settings
        )

        code = self._domain.store.get_documentation(hcl_def)

        self.state.nested_parse(
            StringList(
                code,
                source=str(hcl_def.file),
            ),
            self.content_offset,
            document,
        )

        return document.children

    def _parse_comment_markdown_comment(
        self, hcl_def: HclDefinition
    ) -> list[Node]:
        return self._parse_comment_with_external_parser(hcl_def, "markdown")

    def _parse_comment_restructuredtext_comment(
        self, hcl_def: HclDefinition
    ) -> list[Node]:
        return self._parse_comment_with_external_parser(
            hcl_def, "restructuredtext"
        )

    def _parse_terraform_comment(self, hcl_def: HclDefinition) -> list[Node]:
        markup_id = self.options.get(
            "markup", get_config_terraform_comment_markup(self.env)
        )
        if markup_id:
            return self._parse_comment_with_external_parser(hcl_def, markup_id)
        else:
            return self._parse_comment_with_current_parser(hcl_def)


class TerraformCrossReferenceRole(XRefRole):
    """
    Define a Terraform object reference role.

    Cross referencing Terraform objects works alike crossreference to
    objects of the Python domain.

    The customization of a standard cross-reference can be done either
    by supplying constructor parameters or subclassing and overwriting
    the :meth:`sphinx.roles.XRefRole.process_link` and/or
    the :meth:`sphinx.roles.XRefRole.result_nodes` methods.
    """

    def process_link(
        self,
        env: BuildEnvironment,
        refnode: Element,
        has_explicit_title: bool,
        title: str,
        target: str,
    ) -> tuple[str, str]:
        """
        Process link for a given cross-reference role.

        See also:
            The parent class method docstring is something like

                Called after parsing title and target text, and creating
                the reference node (given in *refnode*).  This method can
                alter the reference node and must return a new (or the same)
                ``(title, target)`` tuple.

        Args:
            env:
                Sphinx build environment.
            refnode:
                The created referenced node, which can be altered here.
            has_explicit_title:
                An explicit title in a role is when a display string is
                provided as part of the role's interpreted text. For example

                .. code-block: rst

                    :ref:`Here is an explicit title<some-reference-target>`

                would diplay an hyperlink to ``some-reference-target`` with
                ``Here is an explicit title`` as the link text.

                This value is also available as a instance member with the
                same name (``self.has_explicit_title``).
            title:
                The link title.
            target:
                The link target identifier.

        Returns:
            Title and target strings.
        """
        log.debug(f"Processing links for {self._role_string()}.")
        current_module = get_current_module(env)
        if current_module:
            refnode[CURRENT_MODULE_KEY] = current_module
        return super().process_link(
            env, refnode, has_explicit_title, title, target
        )

    def result_nodes(
        self,
        document: nodes.document,
        env: BuildEnvironment,
        node: Element,
        is_ref: bool,
    ) -> tuple[list[Node], list[system_message]]:
        """
        Add general index nodes just before returning the finished xref nodes.

        See also:
            The parent class method docstring is something like

                Called before returning the finished nodes.

                *node* is the reference node if one was created (*is_ref*
                is then true), else the content node.  This method can add
                other nodes and must return a ``(nodes, messages)`` tuple
                (the usual return value of a role function).

        Args:
            document:
                Source document where this ref was defined.
            env:
                Current Sphinx build environment.
            node:
                This role's node.
            is_ref:
                True when this is the reference node, else it's the content
                node.

        Returns:
            A tuple having a list of final nodes for this role and a list
            of system messages if appropriate.
        """
        log.debug(f"Resulting nodes for {self._role_string()}.")
        entry = SphinxGeneralIndexEntry(
            entrytype="single",
            entryname=self.target,
            targetid="",  # targetid=self.rawtext,
            mainname=node.attributes.get("refdoc", ""),
            key=None,
        )
        inode = addnodes.index(entries=[entry])
        node.append(inode)
        return [node], []

    def _role_string(self) -> str:
        if self.has_explicit_title:
            return f":{self.name}:`{self.title} <{self.target}>`"
        else:
            return f":{self.name}:`{self.target}`"


class TerraformDefinitionsIndex(Index):
    name = "definitionsindex"
    localname = "Terraform Definitions Index"
    shortname = localname

    def generate(
        self, docnames: Iterable[str] | None = None
    ) -> tuple[list[tuple[str, list[IndexEntry]]], bool]:
        """
        Generate terraform domain index entries.

        Note:
             Entries should be filtered by the docnames provided. To do.

        Args:
            docnames: Restrict source Restructured text documents to these.

        Returns:
            See :meth:`sphinx.domains.Index.generate` for details.
        """
        content_working_copy = defaultdict(list)

        if not isinstance(self.domain, TerraformDomain):
            raise SphinxTerraformError("Incompatible domain class.")

        objects = self.domain.get_objects()

        # generate the expected output, shown below, from the above using the
        # first letter of the npc as a key to group thing
        #
        # name, subtype, docname, anchor, extra, qualifier, description
        #
        # This shows:
        #
        #     D
        #   - **Display Name** *(extra info)* **qualifier:** typ
        #       **Sub Entry** *(extra info)* **qualifier:** typ
        SUBTYPE_NORMAL = 0
        SUBTYPE_WITHSUBS = 1  # noqa: F841
        SUBTYPE_SUB = 2  # noqa: F841

        name_entry: SphinxDomainObjectDescription

        for name_entry in objects:
            first_letter = name_entry.dispname[0].lower()
            content_working_copy[first_letter].append(
                IndexEntry(
                    name_entry.name,
                    SUBTYPE_NORMAL,
                    name_entry.docname,
                    name_entry.anchor,
                    "",  # extra info
                    "",  # qualifier
                    name_entry.type,
                )
            )

        # convert the dict to the sorted list of tuples expected
        content = sorted(content_working_copy.items())

        return content, True


D = TypeVar("D", bound="TerraformDomain")


class SphinxData(NamedTuple):
    identifier: str
    sphinx_obj: SphinxDomainObjectDescription
    module: TerraformModule
    signature: HclSignature
    definition: HclDefinition


class DomainData(TypedDict, total=False):
    version: int
    terraform: dict[Any, Any]
    sphinx: dict[str, SphinxData]


class TerraformDomain(Domain):
    app: Sphinx
    """
    The Sphinx application, set on the ``builder-inited`` event.
    """

    name: ClassVar[str] = "tf"  # ty: ignore[incompatible-attribute-override]
    """
    The domain name, short and unique.
    """

    label: ClassVar[str] = "Terraform"  # ty: ignore[incompatible-attribute-override]
    object_types = {
        "resource": ObjType(t_("resource"), "resource"),
        "variable": ObjType(t_("variable"), "variable"),
        "output": ObjType(t_("output"), "output"),
        "check": ObjType(t_("check"), "check"),
        "action": ObjType(t_("action"), "action"),
        "module": ObjType(t_("module"), "module"),
        "data": ObjType(t_("data"), "data"),
    }
    directives = {
        "resource": TerraformObjectDirective,
        "variable": TerraformObjectDirective,
        "output": TerraformObjectDirective,
        "check": TerraformObjectDirective,
        "action": TerraformObjectDirective,
        "module": TerraformObjectDirective,
        "data": TerraformObjectDirective,
        "currentmodule": TerraformCurrentModule,
        "autovariable": TerraformAutoVariable,
        "autooutput": TerraformAutoOutput,
        "autoresource": TerraformAutoResource,
        "autodata": TerraformAutoData,
        "autocheck": TerraformAutoCheck,
        "autoaction": TerraformAutoAction,
    }
    roles = {
        "resource": TerraformCrossReferenceRole(),
        "variable": TerraformCrossReferenceRole(),
        "output": TerraformCrossReferenceRole(),
        "check": TerraformCrossReferenceRole(),
        "action": TerraformCrossReferenceRole(),
        "module": TerraformCrossReferenceRole(),
        "data": TerraformCrossReferenceRole(),
    }
    indices: ClassVar[list[type[Index]]] = [TerraformDefinitionsIndex]  # ty: ignore[incompatible-attribute-override]
    initial_data: DomainData = {  # type: ignore # base class defined the type as "Dict[Any, Any]"
        "terraform": TerraformStore.initial_data(),
        "sphinx": {},
    }

    @classmethod
    def get_instance(cls: type[D], app_or_env: Sphinx | BuildEnvironment) -> D:
        env = get_env(app_or_env)
        domain = env.get_domain(cls.name)
        return domain  # type: ignore

    @property
    def store(self) -> TerraformStore:
        return TerraformStore(self.data["terraform"])

    @property
    def sphinx_references(self) -> dict[str, SphinxData]:
        return self.data["sphinx"]

    def register(
        self,
        module: TerraformModule,
        signature: HclSignature,
        index: bool = True,
    ) -> HclDefinition:
        """
        Register a definition, and make it known to the domain if indexed.

        Args:
            module: The module of the definition.
            signature: The signature of the definition.
            index:
                Whether to make the definition an object of the domain,
                which allows cross-referencing it and lists it in indices.
        """
        definition = self.store.register(module, signature, self.env.docname)
        if not index:
            return definition
        identifier = make_identifier(signature, module)

        sphinx_obj = SphinxDomainObjectDescription(
            name=str(signature),
            dispname=f"{signature.type.value} {signature}",
            type=signature.type.value,
            docname=self.env.docname,
            anchor=identifier,
            priority=0,
        )

        self.sphinx_references[identifier] = SphinxData(
            identifier, sphinx_obj, module, signature, definition
        )

        return definition

    def get_objects(self) -> Iterable[SphinxDomainObjectDescription]:
        """
        Return an iterable of "object descriptions".

        See Also:
             Parent method :meth:`sphinx.domains.Domain.get_objects`.

        Returns:
            Object descriptions are tuples with six items.
            See :class:`sphinxcontrib_terraform.sphinxapi.SphinxDomainObjectDescription`.
        """
        for sphinx_data in self.sphinx_references.values():
            yield sphinx_data.sphinx_obj

    def resolve_xref(
        self,
        env: "BuildEnvironment",
        fromdocname: str,
        builder: Builder,
        typ: str,
        target: str,
        node: addnodes.pending_xref,
        contnode: Element,
    ) -> nodes.reference | None:
        """
        Resolve the pending_xref *node* with the given *typ* and *target*.

        See also:
            The parent class method docstring is something like

                Resolve the pending_xref *node* with the given *typ* and
                *target*.

                This method should return a new node, to replace the xref
                node, containing the *contnode* which is the markup content
                of the cross-reference.

                If no resolution can be found, None can be returned; the
                xref node will then given to the :event:`missing-reference`
                event, and if that yields no resolution, replaced by *contnode*.

                The method can also raise :exc:`sphinx.environment.NoUri`
                to suppress the :event:`missing-reference` event being emitted.

        Args:
            env:
                Current Sphinx build environment.
            fromdocname:
                Document name where the cross-reference was used.
            builder:
                Current Sphinx builder.
            typ:
                Object type name.
            target:
                Looked up object identifier.
            node:
                Document node for the xref.
            contnode:
                The markup content of the cross-reference.

        If no resolution can be found, ``None`` can be returned;
        the xref node will then given to the ``missing-reference`` event,
        and if that yields no resolution, replaced by contnode.

        Returns:
            A reference node or None if no reference could be resolved.
        """

        def not_found() -> None:
            log.warning(
                "Cross reference to '{!s}' "
                "could not be resolved "
                "within the '{!s}' domain".format(target, self.name),
                location=node,
                type="ref",
                subtype="tf",
            )

        candidates = self._resolve_target(
            target, typ, node.get(CURRENT_MODULE_KEY)
        )

        if not candidates:
            not_found()
            return None

        if len(candidates) == 1:
            sphinx_reference = candidates[0]
            return make_refnode(
                builder,
                fromdocname,
                sphinx_reference.sphinx_obj.docname,
                sphinx_reference.sphinx_obj.anchor,
                contnode,
                str(sphinx_reference.signature),
            )

        modules = ", ".join(sorted({c.module.fullname for c in candidates}))
        log.warning(
            f"Many candidates found for xref to '{typ}' '{target}', "
            f"in the modules: {modules}. "
            "Add the module to the target, like 'module/name'.",
            location=node,
            type="ref",
            subtype="tf",
        )
        return None

    def resolve_any_xref(  # ty: ignore[incompatible-method-override]
        self,
        env: "BuildEnvironment",
        fromdocname: str,
        builder: "Builder",
        target: str,
        node: addnodes.pending_xref,
        contnode: Element,
    ) -> list[tuple[str, nodes.reference]]:
        candidates = self._resolve_target(
            target, None, node.get(CURRENT_MODULE_KEY)
        )

        return [
            (
                f"{self.name}:{sphinx_reference.sphinx_obj.type}",
                make_refnode(
                    builder,
                    fromdocname,
                    sphinx_reference.sphinx_obj.docname,
                    sphinx_reference.sphinx_obj.anchor,
                    contnode,
                    str(sphinx_reference.signature),
                ),
            )
            for sphinx_reference in candidates
        ]

    def _resolve_target(
        self,
        target: str,
        typename: str | None = None,
        current_module: str | None = None,
    ) -> list[SphinxData]:
        match = _TARGET_PATTERN.match(target)

        if not match:
            return []

        matcher = self._make_matcher(target, typename)

        candidates = list(filter(matcher, self.sphinx_references.values()))

        # Like Python's ``currentmodule``: when several modules have a match,
        # the one the reference is written in wins.
        if len(candidates) > 1 and current_module:
            fullname = self._module_fullname(current_module)
            local = [c for c in candidates if c.module.fullname == fullname]
            if local:
                return local
        return candidates

    def _module_fullname(self, module_path: str) -> str:
        """Normalize a ``/`` separated module path like the directives do."""
        try:
            return TerraformModule.from_module_path(
                self.env, module_path
            ).fullname
        except SphinxTerraformError:
            return module_path

    def _make_matcher(
        self, target: str, typename: str | None
    ) -> Callable[[SphinxData], bool]:
        match = _TARGET_PATTERN.match(target)

        if not match:
            return lambda x: False

        def matcher(sphinx_reference: SphinxData) -> bool:
            matched_module = match.group("module")  # matched checked above
            matched_name = match.group("name")  # matched checked above
            matched_type = match.group("type")
            # A hyphen may belong to the name, e.g. ``submodule-input``.
            unprefixed = target[len(match.group("module")) :]

            typename_ok = (
                not typename or typename == sphinx_reference.sphinx_obj.type
            )
            module_ok = not matched_module or (
                self._module_fullname(matched_module.strip("/"))
                == sphinx_reference.module.fullname
            )
            signature_name = str(sphinx_reference.signature)

            def names(candidate: str) -> bool:
                # Whole name, or its trailing dotted parts: ``baz`` finds
                # ``foo_resource.baz``, but ``name`` does not find ``role_name``.
                return signature_name == candidate or signature_name.endswith(
                    f".{candidate}"
                )

            name_ok = not matched_name or (
                names(unprefixed)
                or (
                    matched_type == sphinx_reference.sphinx_obj.type
                    and names(matched_name)
                )
            )

            return all([typename_ok, module_ok, name_ok])

        return matcher

"""Read fictional C/C++ samples as text only. No preprocessing or execution."""

import re
from collections.abc import Iterator
from typing import get_args

import tree_sitter_c
import tree_sitter_cpp
from tree_sitter import Language, Node, Parser

from shared.models import Function, Protocol, Source


def protocol_hint(name: str) -> Protocol:
    """Require one unambiguous protocol token in the function name."""
    # Split before capitals in canSpeed and at the acronym boundary in CANSpeed.
    words = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)
    tokens = set(re.findall(r"[A-Za-z]+", words.upper()))
    matches = tokens.intersection(get_args(Protocol)) - {"UNKNOWN"}
    return next(iter(matches)) if len(matches) == 1 else "UNKNOWN"


def _definitions(root: Node) -> Iterator[Node]:
    """Walk in source order, skipping broken definitions and function bodies."""
    pending = [root]
    while pending:
        node = pending.pop()
        if node.type == "function_definition":
            body = node.child_by_field_name("body")
            if not node.has_error and body and body.type == "compound_statement":
                yield node
        elif node.type not in {"ERROR", "preproc_def", "preproc_function_def"}:
            pending.extend(reversed(node.named_children))


def _declarator(node: Node) -> Node | None:
    """Follow the declared name through simple pointer, reference or array wrappers."""
    part = node.child_by_field_name("declarator")
    while part and part.type in {"pointer_declarator", "reference_declarator",
                                 "array_declarator"}:
        inner = part.child_by_field_name("declarator")
        if inner is None and part.type == "reference_declarator":
            inner = part.named_child(0)
        part = inner
    return part


def _parameters(params: Node) -> tuple[str | None, list[str]]:
    """Keep named fields in order. Only report a common base type, never guess."""
    fields = []
    types = set()
    for param in params.named_children:
        if param.type == "comment":
            continue
        kind = param.child_by_field_name("type")
        name = _declarator(param)
        if name and name.type == "identifier":
            fields.append(name.text.decode())
        if kind and kind.type != "void_type" and kind.text != b"void":
            types.add(kind.text.decode())
        else:
            types.add(None)
    return next(iter(types)) if len(types) == 1 else None, fields


def parse_sources(sources: list[Source]) -> list[Function]:
    """Assign F1 onward by filename then definition position. Treat .h as C."""
    records: list[Function] = []
    for source in sorted(sources, key=lambda item: item.filename):
        if not source.text.strip():
            continue
        grammar = tree_sitter_cpp if source.filename.endswith(".cpp") else tree_sitter_c
        tree = Parser(Language(grammar.language())).parse(source.text.encode())
        for definition in _definitions(tree.root_node):
            signature = _declarator(definition)
            if not signature or signature.type != "function_declarator":
                continue
            name = signature.child_by_field_name("declarator")
            params = signature.child_by_field_name("parameters")
            if not name or name.type not in {"identifier", "field_identifier"} or not params:
                continue
            spelling = name.text.decode()
            data_type, fields = _parameters(params)
            records.append(Function(
                id=f"F{len(records) + 1}",
                name=spelling,
                filename=source.filename,
                line=definition.start_point.row + 1,
                protocol=protocol_hint(spelling),
                data_type=data_type,
                fields=fields,
            ))
    return records

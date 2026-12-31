"""Minimal, namespace-aware ARXML/XML subset extractor for ThreatForge T2.

Supported subset only (not general AUTOSAR):
- ``<AUTOSAR>`` root documents (unnamespaced or namespaced)
- ``<SW-COMPONENT-PROTOTYPE>`` software component prototypes
- ``<ASSEMBLY-SW-CONNECTOR>`` explicit port links using ``<PROVIDER-IREF>`` and
  ``<REQUESTER-IREF>``
- Explicit protocol annotations (``CAN``, ``UART``, ``JTAG``, ``INTERNAL``) and
  explicitly resolved ``<SENDER-RECEIVER-INTERFACE>`` / ``<DATA-TYPE>`` /
  ``<FIELD>`` metadata
"""
from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET

from shared.models import Architecture, Component, Interface

SUPPORTED_ARXML_NAMESPACES = frozenset(
    {
        "",
        "http://autosar.org/schema/r4.0",
        "http://autosar.org/schema/r3.0",
        "http://autosar.org/3.0.2",
        "http://autosar.org/3.1.4",
        "http://autosar.org/3.2.1",
        "http://autosar.org/3.2.2",
    }
)

SUPPORTED_PROTOCOLS = frozenset({"CAN", "UART", "JTAG", "INTERNAL"})

DEFAULT_MAX_BYTES = 5_000_000
DEFAULT_MAX_ELEMENTS = 20_000
DEFAULT_MAX_DEPTH = 64

_DTD_OR_ENTITY_RE = re.compile(
    r"<!\s*(?:DOCTYPE|ENTITY|ELEMENT|ATTLIST|NOTATION)\b",
    re.IGNORECASE,
)
_COMMENT_OR_CDATA_RE = re.compile(
    r"<!--.*?-->|<!\[CDATA\[.*?\]\]>",
    re.DOTALL,
)
_XML_ENCODING_RE = re.compile(
    r"^\s*<\?xml\b[^>]*\bencoding\s*=\s*['\"]([^'\"]+)['\"]",
    re.IGNORECASE,
)
_ALLOWED_ENCODINGS = frozenset({"utf-8", "utf8", "us-ascii", "ascii"})

_UNSUPPORTED_CONSTRUCT_TAGS = frozenset(
    {
        "DELEGATION-SW-CONNECTOR",
        "PASS-THROUGH-SW-CONNECTOR",
        "CLIENT-SERVER-INTERFACE",
        "MODE-SWITCH-INTERFACE",
        "NV-DATA-INTERFACE",
        "PARAMETER-INTERFACE",
        "TRIGGER-INTERFACE",
        "ECU-INSTANCE",
        "ECUC-VALUE-COLLECTION",
    }
)


def _local_name(tag: str) -> str:
    """Return the local XML element name without any ``{namespace}`` prefix."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _extract_namespace(tag: str) -> str:
    """Return the XML namespace URI from ``{namespace}local``, or ``''``."""
    if tag.startswith("{") and "}" in tag:
        return tag[1 : tag.index("}")]
    return ""


def _parse_xml_safely(
    content: bytes,
    max_bytes: int = DEFAULT_MAX_BYTES,
    *,
    max_elements: int = DEFAULT_MAX_ELEMENTS,
    max_depth: int = DEFAULT_MAX_DEPTH,
) -> ET.Element:
    """Safely parse UTF-8 XML bytes using stdlib ElementTree without DTD/entity expansion.

    Enforces byte size, UTF-8 encoding, pre-parse DTD/ENTITY rejection, maximum
    element count, and maximum nesting depth. Raises ``ValueError`` on any failure.
    """
    if max_bytes <= 0 or max_elements <= 0 or max_depth <= 0:
        raise ValueError("XML parser limits must be positive.")
    if not isinstance(content, (bytes, bytearray)) or not content:
        raise ValueError("Empty ARXML/XML byte buffer.")
    raw_bytes = bytes(content)
    if len(raw_bytes) > max_bytes:
        raise ValueError(f"XML/ARXML size {len(raw_bytes)} exceeds limit of {max_bytes} bytes.")

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Unsupported XML encoding; valid UTF-8 is required: {exc}") from exc

    if not text.strip():
        raise ValueError("XML/ARXML document is blank.")

    enc_match = _XML_ENCODING_RE.match(text)
    if enc_match and enc_match.group(1).strip().lower() not in _ALLOWED_ENCODINGS:
        raise ValueError(
            f"Unsupported declared XML encoding {enc_match.group(1)!r}; only UTF-8 is supported."
        )

    sanitized_for_dtd_check = _COMMENT_OR_CDATA_RE.sub("", text)
    if _DTD_OR_ENTITY_RE.search(sanitized_for_dtd_check):
        raise ValueError("DTD and entity declarations are not permitted in ARXML/XML input.")

    root: ET.Element | None = None
    element_count = 0
    depth = 0

    try:
        for event, elem in ET.iterparse(io.StringIO(text), events=("start", "end")):
            if event == "start":
                if root is None:
                    root = elem
                element_count += 1
                if element_count > max_elements:
                    raise ValueError(
                        f"XML element count exceeds limit of {max_elements}."
                    )
                depth += 1
                if depth > max_depth:
                    raise ValueError(
                        f"XML nesting depth exceeds limit of {max_depth}."
                    )
            else:
                depth -= 1
    except ET.ParseError as exc:
        raise ValueError(f"Malformed XML/ARXML document: {exc}") from exc

    if root is None:
        raise ValueError("XML/ARXML document has no root element.")
    return root


def _child_text(elem: ET.Element, local_tag: str) -> str | None:
    """Return stripped text of the first direct child with matching local name."""
    for child in elem:
        if _local_name(child.tag) == local_tag and child.text is not None:
            cleaned = child.text.strip()
            if cleaned:
                return cleaned
    return None


def _find_direct_child(elem: ET.Element, local_tag: str) -> ET.Element | None:
    """Return the first direct child element with matching local name."""
    for child in elem:
        if _local_name(child.tag) == local_tag:
            return child
    return None


def _normalize_ar_path(path: str) -> str:
    """Normalize an AUTOSAR slash-delimited path (e.g., '/Pkg/Comp')."""
    parts = [part.strip() for part in path.strip().split("/") if part.strip()]
    return "/" + "/".join(parts) if parts else ""


def _resolve_ar_ref(
    ref_text: str | None,
    prototypes_by_path: dict[str, str],
    prototypes_by_name: dict[str, str | None],
) -> tuple[str | None, str | None]:
    """Resolve an AUTOSAR component reference to a component ID.

    Matches exact normalized paths first; falls back to short names only when the
    reference has no path separator and the short name is globally unique.
    Returns ``(component_id, error_reason)``.
    """
    if ref_text is None or not ref_text.strip():
        return None, "missing component reference"

    raw = ref_text.strip()
    if "/" in raw:
        norm = _normalize_ar_path(raw)
        if norm in prototypes_by_path:
            comp_id = prototypes_by_path[norm]
            if comp_id is None:
                return None, f"ambiguous duplicate prototype path {norm!r}"
            return comp_id, None
        return None, f"unresolved component path {raw!r}"

    if raw in prototypes_by_name:
        comp_id = prototypes_by_name[raw]
        if comp_id is None:
            return None, f"ambiguous short-name reference {raw!r} matches multiple prototypes"
        return comp_id, None

    return None, f"unresolved component reference {raw!r}"


def _clip_text(value: str, max_len: int = 500) -> str:
    """Trim and bound a string to satisfy the shared Text length constraint."""
    cleaned = value.strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def _normalize_protocol(raw: str | None) -> tuple[str, bool]:
    """Return ``(protocol, is_unsupported_explicit)`` using supported protocol tokens only."""
    if raw is None or not raw.strip():
        return "UNKNOWN", False
    upper = raw.strip().upper()
    if upper in SUPPORTED_PROTOCOLS:
        return upper, False
    return "UNKNOWN", True


def _collect_arxml_symbols(
    root: ET.Element,
) -> tuple[
    list[dict[str, str]],
    dict[str, str | None],
    dict[str, str | None],
    dict[str, dict[str, object]],
    dict[str, dict[str, object]],
    dict[str, str],
    list[ET.Element],
    list[str],
]:
    """Walk the AUTOSAR tree once to index prototypes, ports, interfaces, types, and connectors."""
    prototypes: list[dict[str, str]] = []
    prototypes_by_path: dict[str, str | None] = {}
    short_name_hits: dict[str, list[str]] = {}
    duplicated_short_names: set[str] = set()

    ports_by_path: dict[str, dict[str, object] | None] = {}
    sr_interfaces_by_path: dict[str, dict[str, object] | None] = {}
    data_types_by_path: dict[str, str | None] = {}
    connectors: list[ET.Element] = []
    warnings: list[str] = []
    seen_warnings: set[str] = set()

    def warn(msg: str) -> None:
        clipped = _clip_text(msg)
        if clipped and clipped not in seen_warnings:
            seen_warnings.add(clipped)
            warnings.append(clipped)

    def walk(elem: ET.Element, path_stack: tuple[str, ...]) -> None:
        tag = _local_name(elem.tag)
        short_name = _child_text(elem, "SHORT-NAME")
        next_stack = (*path_stack, short_name) if short_name else path_stack
        current_path = "/" + "/".join(next_stack) if next_stack else ""

        if tag in _UNSUPPORTED_CONSTRUCT_TAGS:
            label = f" {short_name!r}" if short_name else ""
            warn(f"Unsupported AUTOSAR construct <{tag}>{label} ignored.")

        if tag == "SW-COMPONENT-PROTOTYPE":
            comp_name = short_name or elem.attrib.get("id", "").strip()
            if not comp_name:
                warn("Ignored <SW-COMPONENT-PROTOTYPE> without <SHORT-NAME>.")
            else:
                proto_path = "/" + "/".join((*path_stack, comp_name))
                if proto_path in prototypes_by_path:
                    duplicated_short_names.add(comp_name)
                    prototypes_by_path[proto_path] = None
                    warn(f"Duplicate SW-COMPONENT-PROTOTYPE path {proto_path!r}; ignoring duplicate.")
                else:
                    comp_id = f"C{len(prototypes) + 1}"
                    prototypes.append({"id": comp_id, "name": comp_name, "path": proto_path})
                    prototypes_by_path[proto_path] = comp_id
                    short_name_hits.setdefault(comp_name, []).append(comp_id)

        elif tag in ("P-PORT-PROTOTYPE", "R-PORT-PROTOTYPE") and current_path:
            if current_path in ports_by_path:
                ports_by_path[current_path] = None
                warn(f"Duplicate {tag} path {current_path!r}; marking reference ambiguous.")
            else:
                tref = _child_text(elem, "PROVIDED-INTERFACE-TREF") or _child_text(
                    elem, "REQUIRED-INTERFACE-TREF"
                )
                proto_attr = _child_text(elem, "PROTOCOL") or elem.attrib.get("protocol")
                ports_by_path[current_path] = {
                    "kind": tag,
                    "name": short_name,
                    "interface_ref": _normalize_ar_path(tref) if tref else None,
                    "protocol": proto_attr,
                }

        elif tag == "SENDER-RECEIVER-INTERFACE" and current_path:
            if current_path in sr_interfaces_by_path:
                sr_interfaces_by_path[current_path] = None
                warn(f"Duplicate SENDER-RECEIVER-INTERFACE path {current_path!r}; marking reference ambiguous.")
            else:
                iface_proto = _child_text(elem, "PROTOCOL") or elem.attrib.get("protocol")
                data_elements: list[dict[str, str | None]] = []
                de_container = _find_direct_child(elem, "DATA-ELEMENTS")
                search_nodes = list(de_container) if de_container is not None else list(elem)
                for node in search_nodes:
                    if _local_name(node.tag) == "VARIABLE-DATA-PROTOTYPE":
                        field_name = _child_text(node, "SHORT-NAME")
                        type_ref = _child_text(node, "TYPE-TREF")
                        inline_type = _child_text(node, "DATA-TYPE") or node.attrib.get("data-type")
                        data_elements.append(
                            {
                                "field": field_name,
                                "type_ref": _normalize_ar_path(type_ref) if type_ref else None,
                                "inline_type": inline_type,
                            }
                        )
                sr_interfaces_by_path[current_path] = {
                    "name": short_name,
                    "protocol": iface_proto,
                    "data_elements": data_elements,
                }

        elif tag in ("IMPLEMENTATION-DATA-TYPE", "APPLICATION-PRIMITIVE-DATA-TYPE", "SW-BASE-TYPE") and current_path and short_name:
            if current_path in data_types_by_path:
                data_types_by_path[current_path] = None
                warn(f"Duplicate {tag} path {current_path!r}; marking reference ambiguous.")
            else:
                data_types_by_path[current_path] = short_name

        elif tag == "ASSEMBLY-SW-CONNECTOR":
            connectors.append(elem)

        for child in elem:
            walk(child, next_stack)

    walk(root, ())

    prototypes_by_name: dict[str, str | None] = {}
    for name, matches in short_name_hits.items():
        if name in duplicated_short_names or len(matches) != 1:
            prototypes_by_name[name] = None
        else:
            prototypes_by_name[name] = matches[0]

    return (
        prototypes,
        prototypes_by_path,
        prototypes_by_name,
        ports_by_path,
        sr_interfaces_by_path,
        data_types_by_path,
        connectors,
        warnings,
    )


def _extract_connector_metadata(
    conn_elem: ET.Element,
    conn_name: str,
    ports_by_path: dict[str, dict[str, object] | None],
    sr_interfaces_by_path: dict[str, dict[str, object] | None],
    data_types_by_path: dict[str, str | None],
) -> tuple[str, str | None, list[str], list[str]]:
    """Extract explicit protocol, data_type, fields, and metadata warnings for a connector."""
    warnings: list[str] = []

    prov_iref = _find_direct_child(conn_elem, "PROVIDER-IREF")
    req_iref = _find_direct_child(conn_elem, "REQUESTER-IREF")
    p_port_ref = _child_text(prov_iref, "TARGET-P-PORT-REF") if prov_iref is not None else None
    r_port_ref = _child_text(req_iref, "TARGET-R-PORT-REF") if req_iref is not None else None

    p_port: dict[str, object] | None = None
    ambiguous_or_missing_port = False
    if p_port_ref:
        norm_p = _normalize_ar_path(p_port_ref)
        if norm_p not in ports_by_path:
            ambiguous_or_missing_port = True
            warnings.append(
                f"Connector {conn_name!r} references unresolved provider port {p_port_ref!r}."
            )
        elif ports_by_path[norm_p] is None:
            ambiguous_or_missing_port = True
            warnings.append(
                f"Connector {conn_name!r} references ambiguous duplicate provider port {p_port_ref!r}."
            )
        else:
            p_port = ports_by_path[norm_p]

    r_port: dict[str, object] | None = None
    if r_port_ref:
        norm_r = _normalize_ar_path(r_port_ref)
        if norm_r not in ports_by_path:
            ambiguous_or_missing_port = True
            warnings.append(
                f"Connector {conn_name!r} references unresolved requester port {r_port_ref!r}."
            )
        elif ports_by_path[norm_r] is None:
            ambiguous_or_missing_port = True
            warnings.append(
                f"Connector {conn_name!r} references ambiguous duplicate requester port {r_port_ref!r}."
            )
        else:
            r_port = ports_by_path[norm_r]

    # Validate both provider and requester port interfaces independently without stopping early.
    resolved_ifaces: list[tuple[str, str, dict[str, object]]] = []
    unresolved_iface_ref = False
    for role, port in (("provider", p_port), ("requester", r_port)):
        if port and port.get("interface_ref"):
            ref_path = str(port["interface_ref"])
            if ref_path not in sr_interfaces_by_path:
                unresolved_iface_ref = True
                warnings.append(
                    f"Connector {conn_name!r} {role} port references unresolved interface {ref_path!r}."
                )
            elif sr_interfaces_by_path[ref_path] is None:
                unresolved_iface_ref = True
                warnings.append(
                    f"Connector {conn_name!r} {role} port references ambiguous duplicate interface {ref_path!r}."
                )
            else:
                resolved_ifaces.append((role, ref_path, sr_interfaces_by_path[ref_path]))

    sr_iface: dict[str, object] | None = None
    distinct_iface_paths = {ref_path for _, ref_path, _ in resolved_ifaces}
    if len(distinct_iface_paths) > 1:
        p_ref = next((ref for role, ref, _ in resolved_ifaces if role == "provider"), None)
        r_ref = next((ref for role, ref, _ in resolved_ifaces if role == "requester"), None)
        warnings.append(
            f"Connector {conn_name!r} port interface mismatch: provider uses {p_ref!r}, requester uses {r_ref!r}."
        )
    elif len(resolved_ifaces) == 1 and (unresolved_iface_ref or ambiguous_or_missing_port):
        warnings.append(
            f"Connector {conn_name!r} has inconsistent port interface references; omitting port-derived metadata."
        )
    elif resolved_ifaces and not unresolved_iface_ref and not ambiguous_or_missing_port:
        sr_iface = resolved_ifaces[0][2]

    raw_protocol = (
        _child_text(conn_elem, "PROTOCOL")
        or conn_elem.attrib.get("protocol")
        or (str(sr_iface["protocol"]) if sr_iface and sr_iface.get("protocol") else None)
        or (str(p_port["protocol"]) if p_port and p_port.get("protocol") else None)
        or (str(r_port["protocol"]) if r_port and r_port.get("protocol") else None)
    )
    protocol, unsupported_proto = _normalize_protocol(raw_protocol)
    if unsupported_proto:
        warnings.append(
            f"Unsupported explicit protocol {raw_protocol!r} on connector {conn_name!r}; using UNKNOWN."
        )
    elif protocol == "UNKNOWN":
        warnings.append(f"No explicit protocol declared for connector {conn_name!r}; using UNKNOWN.")

    # Extract explicit fields and data_type without inferring from connector names.
    fields: list[str] = []
    explicit_types: list[str] = []

    direct_type = _child_text(conn_elem, "DATA-TYPE") or conn_elem.attrib.get("data-type") or conn_elem.attrib.get("data_type")
    if direct_type and direct_type.strip():
        explicit_types.append(direct_type.strip())

    for child in conn_elem:
        cname = _local_name(child.tag)
        if cname == "FIELD" and child.text and child.text.strip():
            fields.append(child.text.strip())
        elif cname == "FIELDS":
            for sub in child:
                if _local_name(sub.tag) == "FIELD" and sub.text and sub.text.strip():
                    fields.append(sub.text.strip())

    if sr_iface:
        for de in sr_iface.get("data_elements", []):
            field_name = de.get("field")
            if field_name:
                fields.append(str(field_name))
            inline_type = de.get("inline_type")
            type_ref = de.get("type_ref")
            if inline_type:
                explicit_types.append(str(inline_type))
            elif type_ref:
                if type_ref not in data_types_by_path:
                    warnings.append(
                        f"Unresolved TYPE-TREF {type_ref!r} on connector {conn_name!r}; keeping data_type null."
                    )
                elif data_types_by_path[type_ref] is None:
                    warnings.append(
                        f"Ambiguous duplicate TYPE-TREF {type_ref!r} on connector {conn_name!r}; keeping data_type null."
                    )
                else:
                    explicit_types.append(data_types_by_path[type_ref])

    # Deduplicate fields preserving order.
    dedup_fields = list(dict.fromkeys(fields))
    unique_types = list(dict.fromkeys(explicit_types))
    if len(unique_types) == 1:
        data_type: str | None = unique_types[0]
    elif len(unique_types) > 1:
        data_type = None
        warnings.append(
            f"Multiple distinct data types {unique_types} on connector {conn_name!r}; keeping data_type null."
        )
    else:
        data_type = None

    return protocol, data_type, dedup_fields, warnings


def extract_arxml_architecture(
    content: bytes,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> Architecture:
    """Extract a validated shared ``Architecture`` from the minimal ARXML/XML subset."""
    root = _parse_xml_safely(content, max_bytes=max_bytes)

    root_local = _local_name(root.tag)
    if root_local != "AUTOSAR":
        raise ValueError(f"Unsupported XML root element <{root_local}>; expected <AUTOSAR>.")

    warnings: list[str] = []
    seen_warnings: set[str] = set()

    def add_warning(msg: str) -> None:
        clipped = _clip_text(msg)
        if clipped and clipped not in seen_warnings:
            seen_warnings.add(clipped)
            warnings.append(clipped)

    namespace = _extract_namespace(root.tag)
    if namespace not in SUPPORTED_ARXML_NAMESPACES:
        add_warning(
            f"Unrecognized AUTOSAR namespace {namespace!r}; parsing matching local XML elements only."
        )

    (
        prototypes,
        prototypes_by_path,
        prototypes_by_name,
        ports_by_path,
        sr_interfaces_by_path,
        data_types_by_path,
        connectors,
        walk_warnings,
    ) = _collect_arxml_symbols(root)

    for w in walk_warnings:
        add_warning(w)

    if not prototypes:
        add_warning("No <SW-COMPONENT-PROTOTYPE> components found in ARXML/XML document.")

    comp_order = {proto["id"]: idx for idx, proto in enumerate(prototypes, start=1)}
    components = [
        Component(id=proto["id"], name=_clip_text(proto["name"]))
        for proto in prototypes
    ]

    sortable_ifaces: list[tuple[tuple[int, int, str], dict[str, object]]] = []
    for idx, conn_elem in enumerate(connectors, start=1):
        conn_name = _child_text(conn_elem, "SHORT-NAME") or conn_elem.attrib.get("id", "").strip() or f"Connector_{idx}"
        prov_iref = _find_direct_child(conn_elem, "PROVIDER-IREF")
        req_iref = _find_direct_child(conn_elem, "REQUESTER-IREF")

        if prov_iref is None or req_iref is None:
            add_warning(
                f"Skipped connector {conn_name!r}: missing PROVIDER-IREF or REQUESTER-IREF."
            )
            continue

        prov_ref = _child_text(prov_iref, "CONTEXT-COMPONENT-REF")
        req_ref = _child_text(req_iref, "CONTEXT-COMPONENT-REF")

        source_id, src_err = _resolve_ar_ref(prov_ref, prototypes_by_path, prototypes_by_name)
        target_id, tgt_err = _resolve_ar_ref(req_ref, prototypes_by_path, prototypes_by_name)

        if source_id is None or target_id is None:
            reasons = [r for r in (src_err, tgt_err) if r]
            add_warning(f"Skipped connector {conn_name!r}: {'; '.join(reasons)}.")
            continue

        protocol, data_type, fields, meta_warnings = _extract_connector_metadata(
            conn_elem,
            conn_name,
            ports_by_path,
            sr_interfaces_by_path,
            data_types_by_path,
        )
        for w in meta_warnings:
            add_warning(w)

        sort_key = (
            comp_order[source_id],
            comp_order[target_id],
            conn_name.lower(),
        )
        sortable_ifaces.append(
            (
                sort_key,
                {
                    "name": _clip_text(conn_name),
                    "source_id": source_id,
                    "target_id": target_id,
                    "protocol": protocol,
                    "data_type": _clip_text(data_type) if data_type is not None else None,
                    "fields": [_clip_text(f) for f in fields],
                    "confidence": None,
                },
            )
        )

    sortable_ifaces.sort(key=lambda item: item[0])
    interfaces = [
        Interface(
            id=f"I{idx}",
            name=str(item["name"]),
            source_id=str(item["source_id"]),
            target_id=str(item["target_id"]),
            protocol=str(item["protocol"]),
            data_type=item["data_type"],
            fields=list(item["fields"]),
            confidence=None,
        )
        for idx, (_, item) in enumerate(sortable_ifaces, start=1)
    ]

    payload = {
        "version": "1.0",
        "components": [c.model_dump() for c in components],
        "interfaces": [i.model_dump() for i in interfaces],
        "warnings": warnings,
    }
    return Architecture.model_validate(payload)

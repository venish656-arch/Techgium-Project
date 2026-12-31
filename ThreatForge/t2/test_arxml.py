"""Unit tests for Milestone 3.3 minimal ARXML/XML extraction in t2/arxml.py."""
from __future__ import annotations

import pytest

from shared.models import Architecture
from t2.arxml import (
    _extract_namespace,
    _local_name,
    _parse_xml_safely,
    _resolve_ar_ref,
    extract_arxml_architecture,
)


def test_namespaced_autosar_three_components_two_connectors() -> None:
    """Extract C1..C3 and directed I1..I2 with explicit metadata from namespaced ARXML."""
    arxml = b"""<?xml version="1.0" encoding="UTF-8"?>
<AUTOSAR xmlns="http://autosar.org/schema/r4.0">
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>Vehicle</SHORT-NAME>
      <ELEMENTS>
        <IMPLEMENTATION-DATA-TYPE>
          <SHORT-NAME>uint16_t</SHORT-NAME>
        </IMPLEMENTATION-DATA-TYPE>
        <IMPLEMENTATION-DATA-TYPE>
          <SHORT-NAME>uint8_t</SHORT-NAME>
        </IMPLEMENTATION-DATA-TYPE>
        <SENDER-RECEIVER-INTERFACE protocol="CAN">
          <SHORT-NAME>SpeedIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>speed</SHORT-NAME>
              <TYPE-TREF DEST="IMPLEMENTATION-DATA-TYPE">/Vehicle/uint16_t</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>
        <SENDER-RECEIVER-INTERFACE protocol="UART">
          <SHORT-NAME>StatusIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>status</SHORT-NAME>
              <TYPE-TREF DEST="IMPLEMENTATION-DATA-TYPE">/Vehicle/uint8_t</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>SensorType</SHORT-NAME>
          <PORTS>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>OutSpeed</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF DEST="SENDER-RECEIVER-INTERFACE">/Vehicle/SpeedIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>GatewayType</SHORT-NAME>
          <PORTS>
            <R-PORT-PROTOTYPE>
              <SHORT-NAME>InSpeed</SHORT-NAME>
              <REQUIRED-INTERFACE-TREF DEST="SENDER-RECEIVER-INTERFACE">/Vehicle/SpeedIf</REQUIRED-INTERFACE-TREF>
            </R-PORT-PROTOTYPE>
            <R-PORT-PROTOTYPE>
              <SHORT-NAME>InStatus</SHORT-NAME>
              <REQUIRED-INTERFACE-TREF DEST="SENDER-RECEIVER-INTERFACE">/Vehicle/StatusIf</REQUIRED-INTERFACE-TREF>
            </R-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>DebugType</SHORT-NAME>
          <PORTS>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>OutStatus</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF DEST="SENDER-RECEIVER-INTERFACE">/Vehicle/StatusIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <COMPOSITION-SW-COMPONENT-TYPE>
          <SHORT-NAME>TopComposition</SHORT-NAME>
          <COMPONENTS>
            <SW-COMPONENT-PROTOTYPE>
              <SHORT-NAME>SensorUnit</SHORT-NAME>
              <TYPE-TREF DEST="APPLICATION-SW-COMPONENT-TYPE">/Vehicle/SensorType</TYPE-TREF>
            </SW-COMPONENT-PROTOTYPE>
            <SW-COMPONENT-PROTOTYPE>
              <SHORT-NAME>GatewayUnit</SHORT-NAME>
              <TYPE-TREF DEST="APPLICATION-SW-COMPONENT-TYPE">/Vehicle/GatewayType</TYPE-TREF>
            </SW-COMPONENT-PROTOTYPE>
            <SW-COMPONENT-PROTOTYPE>
              <SHORT-NAME>DebugUnit</SHORT-NAME>
              <TYPE-TREF DEST="APPLICATION-SW-COMPONENT-TYPE">/Vehicle/DebugType</TYPE-TREF>
            </SW-COMPONENT-PROTOTYPE>
          </COMPONENTS>
          <CONNECTORS>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>DebugToGateway</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF DEST="SW-COMPONENT-PROTOTYPE">/Vehicle/TopComposition/DebugUnit</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF DEST="P-PORT-PROTOTYPE">/Vehicle/DebugType/OutStatus</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF DEST="SW-COMPONENT-PROTOTYPE">/Vehicle/TopComposition/GatewayUnit</CONTEXT-COMPONENT-REF>
                <TARGET-R-PORT-REF DEST="R-PORT-PROTOTYPE">/Vehicle/GatewayType/InStatus</TARGET-R-PORT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>SensorToGateway</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF DEST="SW-COMPONENT-PROTOTYPE">/Vehicle/TopComposition/SensorUnit</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF DEST="P-PORT-PROTOTYPE">/Vehicle/SensorType/OutSpeed</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF DEST="SW-COMPONENT-PROTOTYPE">/Vehicle/TopComposition/GatewayUnit</CONTEXT-COMPONENT-REF>
                <TARGET-R-PORT-REF DEST="R-PORT-PROTOTYPE">/Vehicle/GatewayType/InSpeed</TARGET-R-PORT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
          </CONNECTORS>
        </COMPOSITION-SW-COMPONENT-TYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(arxml)
    assert isinstance(arch, Architecture)
    assert arch.version == "1.0"
    assert arch.warnings == []

    assert [(c.id, c.name) for c in arch.components] == [
        ("C1", "SensorUnit"),
        ("C2", "GatewayUnit"),
        ("C3", "DebugUnit"),
    ]
    # Sorted deterministically by source order: C1->C2 becomes I1, C3->C2 becomes I2.
    assert len(arch.interfaces) == 2
    i1, i2 = arch.interfaces
    assert (i1.id, i1.name, i1.source_id, i1.target_id) == ("I1", "SensorToGateway", "C1", "C2")
    assert i1.protocol == "CAN"
    assert i1.data_type == "uint16_t"
    assert i1.fields == ["speed"]
    assert i1.confidence is None

    assert (i2.id, i2.name, i2.source_id, i2.target_id) == ("I2", "DebugToGateway", "C3", "C2")
    assert i2.protocol == "UART"
    assert i2.data_type == "uint8_t"
    assert i2.fields == ["status"]
    assert i2.confidence is None


def test_unnamespaced_autosar_and_explicit_connector_metadata() -> None:
    """Support unnamespaced AUTOSAR XML with unique short-name refs and explicit connector tags."""
    xml_data = b"""<?xml version="1.0" encoding="utf-8"?>
<AUTOSAR>
  <COMPOSITION-SW-COMPONENT-TYPE>
    <SHORT-NAME>Bench</SHORT-NAME>
    <COMPONENTS>
      <SW-COMPONENT-PROTOTYPE><SHORT-NAME>NodeA</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
      <SW-COMPONENT-PROTOTYPE><SHORT-NAME>NodeB</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
    </COMPONENTS>
    <CONNECTORS>
      <ASSEMBLY-SW-CONNECTOR>
        <SHORT-NAME>BusLink</SHORT-NAME>
        <PROTOCOL>JTAG</PROTOCOL>
        <DATA-TYPE>uint32_t</DATA-TYPE>
        <FIELDS><FIELD>idcode</FIELD><FIELD>flags</FIELD></FIELDS>
        <PROVIDER-IREF><CONTEXT-COMPONENT-REF>NodeB</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
        <REQUESTER-IREF><CONTEXT-COMPONENT-REF>NodeA</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
      </ASSEMBLY-SW-CONNECTOR>
    </CONNECTORS>
  </COMPOSITION-SW-COMPONENT-TYPE>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "NodeA"), ("C2", "NodeB")]
    assert len(arch.interfaces) == 1
    iface = arch.interfaces[0]
    assert (iface.id, iface.source_id, iface.target_id) == ("I1", "C2", "C1")
    assert iface.protocol == "JTAG"
    assert iface.data_type == "uint32_t"
    assert iface.fields == ["idcode", "flags"]
    assert iface.confidence is None


def test_unknown_namespace_and_missing_metadata_defaults() -> None:
    """Warn on unrecognized AUTOSAR namespace and keep missing metadata null/empty/UNKNOWN."""
    xml_data = b"""<AUTOSAR xmlns="http://example.com/custom-arxml">
  <COMPONENTS>
    <SW-COMPONENT-PROTOTYPE><SHORT-NAME>CAN_Producer</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
    <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Consumer</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
  </COMPONENTS>
  <CONNECTORS>
    <ASSEMBLY-SW-CONNECTOR>
      <SHORT-NAME>CAN_Hint_Only</SHORT-NAME>
      <PROVIDER-IREF><CONTEXT-COMPONENT-REF>/CAN_Producer</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
      <REQUESTER-IREF><CONTEXT-COMPONENT-REF>/Consumer</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
    </ASSEMBLY-SW-CONNECTOR>
  </CONNECTORS>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert any("namespace" in w.lower() for w in arch.warnings)
    assert len(arch.interfaces) == 1
    iface = arch.interfaces[0]
    # Protocol must NOT be inferred from 'CAN_Producer' or 'CAN_Hint_Only'.
    assert iface.protocol == "UNKNOWN"
    assert iface.data_type is None
    assert iface.fields == []
    assert iface.confidence is None
    assert any("no explicit protocol" in w.lower() for w in arch.warnings)


def test_unresolved_references_and_ambiguous_short_names() -> None:
    """Skip connectors with unresolved or ambiguous short-name component refs and emit warnings."""
    xml_data = b"""<AUTOSAR xmlns="http://autosar.org/schema/r4.0">
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>PkgA</SHORT-NAME>
      <ELEMENTS>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Shared</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Target</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
      </ELEMENTS>
    </AR-PACKAGE>
    <AR-PACKAGE>
      <SHORT-NAME>PkgB</SHORT-NAME>
      <ELEMENTS>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Shared</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
  <CONNECTORS>
    <ASSEMBLY-SW-CONNECTOR>
      <SHORT-NAME>AmbiguousLink</SHORT-NAME>
      <PROVIDER-IREF><CONTEXT-COMPONENT-REF>Shared</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
      <REQUESTER-IREF><CONTEXT-COMPONENT-REF>Target</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
    </ASSEMBLY-SW-CONNECTOR>
    <ASSEMBLY-SW-CONNECTOR>
      <SHORT-NAME>MissingLink</SHORT-NAME>
      <PROVIDER-IREF><CONTEXT-COMPONENT-REF>/PkgA/Target</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
      <REQUESTER-IREF><CONTEXT-COMPONENT-REF>/PkgA/DoesNotExist</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
    </ASSEMBLY-SW-CONNECTOR>
  </CONNECTORS>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert [(c.id, c.name) for c in arch.components] == [
        ("C1", "Shared"),
        ("C2", "Target"),
        ("C3", "Shared"),
    ]
    assert arch.interfaces == []
    warnings_text = " ".join(arch.warnings).lower()
    assert "ambiguous short-name reference" in warnings_text
    assert "unresolved component path" in warnings_text


def test_unsupported_constructs_and_duplicate_prototype_paths() -> None:
    """Warn on unsupported connector/interface constructs and duplicate prototype paths."""
    xml_data = b"""<AUTOSAR>
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>Sys</SHORT-NAME>
      <ELEMENTS>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>DupNode</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>DupNode</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Peer</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <CLIENT-SERVER-INTERFACE><SHORT-NAME>ServiceIf</SHORT-NAME></CLIENT-SERVER-INTERFACE>
        <DELEGATION-SW-CONNECTOR><SHORT-NAME>Deleg1</SHORT-NAME></DELEGATION-SW-CONNECTOR>
        <ASSEMBLY-SW-CONNECTOR>
          <SHORT-NAME>LinkToDup</SHORT-NAME>
          <PROVIDER-IREF><CONTEXT-COMPONENT-REF>/Sys/DupNode</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
          <REQUESTER-IREF><CONTEXT-COMPONENT-REF>/Sys/Peer</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
        </ASSEMBLY-SW-CONNECTOR>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    # Only the first DupNode + Peer are kept; no duplicate ID or crashed Architecture validation.
    assert [(c.id, c.name) for c in arch.components] == [("C1", "DupNode"), ("C2", "Peer")]
    assert arch.interfaces == []
    warnings_text = " ".join(arch.warnings)
    assert "CLIENT-SERVER-INTERFACE" in warnings_text
    assert "DELEGATION-SW-CONNECTOR" in warnings_text
    assert "Duplicate SW-COMPONENT-PROTOTYPE path" in warnings_text


def test_reject_empty_oversized_malformed_and_non_autosar_xml() -> None:
    """Reject empty, oversized, non-UTF8, malformed, and non-AUTOSAR XML inputs."""
    with pytest.raises(ValueError, match="Empty"):
        extract_arxml_architecture(b"")

    oversized = b"<AUTOSAR/>" + b" " * 5_000_001
    with pytest.raises(ValueError, match="exceeds limit"):
        extract_arxml_architecture(oversized)

    with pytest.raises(ValueError, match="encoding"):
        extract_arxml_architecture(b"\xff\xfe<\x00A\x00U\x00T\x00O\x00S\x00A\x00R\x00/\x00>")

    with pytest.raises(ValueError, match="Malformed"):
        extract_arxml_architecture(b"<AUTOSAR><BROKEN></AUTOSAR>")

    with pytest.raises(ValueError, match="expected <AUTOSAR>"):
        extract_arxml_architecture(b"<Diagram><Box name='A'/></Diagram>")


def test_reject_dtd_and_internal_external_entities() -> None:
    """Block DTD, internal entity expansion (Billion Laughs), and external entity payloads."""
    doctype_xml = b"<!DOCTYPE AUTOSAR><AUTOSAR/>"
    with pytest.raises(ValueError, match="DTD and entity"):
        _parse_xml_safely(doctype_xml)

    internal_entity_xml = (
        b'<?xml version="1.0" encoding="utf-8"?>'
        b'<!DOCTYPE AUTOSAR [<!ENTITY a "lol"><!ENTITY b "&a;&a;">]>'
        b"<AUTOSAR><SHORT-NAME>&b;</SHORT-NAME></AUTOSAR>"
    )
    with pytest.raises(ValueError, match="DTD and entity"):
        extract_arxml_architecture(internal_entity_xml)

    external_entity_xml = (
        b'<?xml version="1.0" encoding="utf-8"?>'
        b'<!DOCTYPE AUTOSAR [<!ENTITY secret SYSTEM "file:///etc/passwd">]>'
        b"<AUTOSAR><SHORT-NAME>&secret;</SHORT-NAME></AUTOSAR>"
    )
    with pytest.raises(ValueError, match="DTD and entity"):
        extract_arxml_architecture(external_entity_xml)


def test_reject_excessive_element_count_and_nesting_depth() -> None:
    """Enforce bounded element count and nesting depth limits during XML parsing."""
    many_elements = ("<AUTOSAR>" + "<A/>" * 50 + "</AUTOSAR>").encode("utf-8")
    with pytest.raises(ValueError, match="element count"):
        _parse_xml_safely(many_elements, max_elements=20)

    deeply_nested = ("<AUTOSAR>" + "<A>" * 25 + "</A>" * 25 + "</AUTOSAR>").encode("utf-8")
    with pytest.raises(ValueError, match="nesting depth"):
        _parse_xml_safely(deeply_nested, max_depth=10)


def test_namespace_and_ref_helpers() -> None:
    """Verify helper functions directly."""
    assert _local_name("{http://autosar.org/schema/r4.0}AUTOSAR") == "AUTOSAR"
    assert _local_name("AUTOSAR") == "AUTOSAR"
    assert _extract_namespace("{http://autosar.org/schema/r4.0}AUTOSAR") == "http://autosar.org/schema/r4.0"
    assert _extract_namespace("AUTOSAR") == ""

    comp_id, err = _resolve_ar_ref("/Pkg/UnitA", {"/Pkg/UnitA": "C1"}, {"UnitA": "C1"})
    assert (comp_id, err) == ("C1", None)

    comp_id, err = _resolve_ar_ref("UnitA", {"/Pkg/UnitA": "C1"}, {"UnitA": "C1"})
    assert (comp_id, err) == ("C1", None)


def test_duplicate_prototype_path_blocks_short_name_fallback() -> None:
    """A duplicated prototype path must make bare short-name refs ambiguous, not resolve to C1."""
    xml_data = b"""<AUTOSAR>
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>Sys</SHORT-NAME>
      <ELEMENTS>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>DupNode</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>DupNode</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Peer</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
        <ASSEMBLY-SW-CONNECTOR>
          <SHORT-NAME>ShortNameDupLink</SHORT-NAME>
          <PROVIDER-IREF><CONTEXT-COMPONENT-REF>DupNode</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
          <REQUESTER-IREF><CONTEXT-COMPONENT-REF>Peer</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
        </ASSEMBLY-SW-CONNECTOR>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "DupNode"), ("C2", "Peer")]
    assert arch.interfaces == []
    warnings_text = " ".join(arch.warnings).lower()
    assert "duplicate sw-component-prototype path" in warnings_text
    assert "ambiguous short-name reference 'dupnode'" in warnings_text


def test_comments_and_cdata_with_declaration_text_are_accepted() -> None:
    """Harmless <!DOCTYPE/<!ENTITY text inside XML comments and CDATA must not be rejected."""
    xml_data = b"""<?xml version="1.0" encoding="utf-8"?>
<AUTOSAR>
  <!-- Example note: <!DOCTYPE AUTOSAR> and <!ENTITY x "1"> are disallowed outside comments -->
  <DESC><![CDATA[Sample documentation containing <!DOCTYPE foo> and <!ENTITY bar "baz">]]></DESC>
  <COMPONENTS>
    <SW-COMPONENT-PROTOTYPE><SHORT-NAME>UnitA</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
    <SW-COMPONENT-PROTOTYPE><SHORT-NAME>UnitB</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
  </COMPONENTS>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "UnitA"), ("C2", "UnitB")]


def test_id_attribute_fallback_appends_to_parent_path() -> None:
    """Multiple id-attributed prototypes without SHORT-NAME under one parent must not collide."""
    xml_data = b"""<AUTOSAR>
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>Veh</SHORT-NAME>
      <ELEMENTS>
        <COMPOSITION-SW-COMPONENT-TYPE>
          <SHORT-NAME>Top</SHORT-NAME>
          <COMPONENTS>
            <SW-COMPONENT-PROTOTYPE id="SensorBox" />
            <SW-COMPONENT-PROTOTYPE id="GatewayBox" />
          </COMPONENTS>
          <CONNECTORS>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>IdLink</SHORT-NAME>
              <PROVIDER-IREF><CONTEXT-COMPONENT-REF>/Veh/Top/SensorBox</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
              <REQUESTER-IREF><CONTEXT-COMPONENT-REF>/Veh/Top/GatewayBox</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
          </CONNECTORS>
        </COMPOSITION-SW-COMPONENT-TYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "SensorBox"), ("C2", "GatewayBox")]
    assert len(arch.interfaces) == 1
    assert (arch.interfaces[0].source_id, arch.interfaces[0].target_id) == ("C1", "C2")
    assert not any("duplicate" in w.lower() for w in arch.warnings)


def test_utf8_bom_accepted_and_unsupported_declared_encoding_rejected() -> None:
    """Accept UTF-8 BOM payloads and reject non-UTF-8 declared XML encodings."""
    bom_xml = b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?><AUTOSAR><SW-COMPONENT-PROTOTYPE><SHORT-NAME>ECU</SHORT-NAME></SW-COMPONENT-PROTOTYPE></AUTOSAR>"
    arch = extract_arxml_architecture(bom_xml)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "ECU")]

    for bad_enc in (b"ISO-8859-1", b"utf-16"):
        payload = b'<?xml version="1.0" encoding="' + bad_enc + b'"?><AUTOSAR/>'
        with pytest.raises(ValueError, match="Unsupported declared XML encoding"):
            extract_arxml_architecture(payload)


def test_port_interface_validation_warnings_and_mismatches() -> None:
    """Warn on unresolved provider/requester ports, unresolved interfaces, and mismatched interfaces."""
    xml_data = b"""<AUTOSAR xmlns="http://autosar.org/schema/r4.0">
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>Pkg</SHORT-NAME>
      <ELEMENTS>
        <SENDER-RECEIVER-INTERFACE protocol="CAN"><SHORT-NAME>IfA</SHORT-NAME></SENDER-RECEIVER-INTERFACE>
        <SENDER-RECEIVER-INTERFACE protocol="UART"><SHORT-NAME>IfB</SHORT-NAME></SENDER-RECEIVER-INTERFACE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>CompA</SHORT-NAME>
          <PORTS>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>PGoodA</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/Pkg/IfA</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>PBadIf</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/Pkg/MissingIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>CompB</SHORT-NAME>
          <PORTS>
            <R-PORT-PROTOTYPE>
              <SHORT-NAME>RGoodB</SHORT-NAME>
              <REQUIRED-INTERFACE-TREF>/Pkg/IfB</REQUIRED-INTERFACE-TREF>
            </R-PORT-PROTOTYPE>
            <R-PORT-PROTOTYPE>
              <SHORT-NAME>RBadIf</SHORT-NAME>
              <REQUIRED-INTERFACE-TREF>/Pkg/MissingReqIf</REQUIRED-INTERFACE-TREF>
            </R-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <COMPOSITION-SW-COMPONENT-TYPE>
          <SHORT-NAME>Sys</SHORT-NAME>
          <COMPONENTS>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>NodeA</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>NodeB</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
          </COMPONENTS>
          <CONNECTORS>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>MismatchConn</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Sys/NodeA</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/Pkg/CompA/PGoodA</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Sys/NodeB</CONTEXT-COMPONENT-REF>
                <TARGET-R-PORT-REF>/Pkg/CompB/RGoodB</TARGET-R-PORT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>BadPortsConn</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Sys/NodeA</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/Pkg/CompA/MissingPPort</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Sys/NodeB</CONTEXT-COMPONENT-REF>
                <TARGET-R-PORT-REF>/Pkg/CompB/MissingRPort</TARGET-R-PORT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>ProviderGoodRequesterBadIf</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Sys/NodeA</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/Pkg/CompA/PGoodA</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/Pkg/Sys/NodeB</CONTEXT-COMPONENT-REF>
                <TARGET-R-PORT-REF>/Pkg/CompB/RBadIf</TARGET-R-PORT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
          </CONNECTORS>
        </COMPOSITION-SW-COMPONENT-TYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert len(arch.interfaces) == 3
    # Neither MismatchConn nor ProviderGoodRequesterBadIf should silently pick IfA's protocol.
    for iface in arch.interfaces:
        assert iface.protocol == "UNKNOWN"
        assert iface.data_type is None
        assert iface.fields == []

    warnings_text = " ".join(arch.warnings)
    assert "port interface mismatch" in warnings_text
    assert "unresolved provider port '/Pkg/CompA/MissingPPort'" in warnings_text
    assert "unresolved requester port '/Pkg/CompB/MissingRPort'" in warnings_text
    assert "requester port references unresolved interface '/Pkg/MissingReqIf'" in warnings_text


def test_unresolved_type_conflicting_types_unsupported_protocol_and_missing_iref() -> None:
    """Verify unresolved TYPE-TREF, conflicting data types, unsupported protocol SPI, and missing IREF."""
    xml_data = b"""<AUTOSAR>
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>App</SHORT-NAME>
      <ELEMENTS>
        <IMPLEMENTATION-DATA-TYPE><SHORT-NAME>uint8_t</SHORT-NAME></IMPLEMENTATION-DATA-TYPE>
        <IMPLEMENTATION-DATA-TYPE><SHORT-NAME>uint16_t</SHORT-NAME></IMPLEMENTATION-DATA-TYPE>
        <SENDER-RECEIVER-INTERFACE protocol="SPI">
          <SHORT-NAME>UnresolvedTypeIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>sig1</SHORT-NAME>
              <TYPE-TREF>/App/NoSuchType</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>
        <SENDER-RECEIVER-INTERFACE protocol="CAN">
          <SHORT-NAME>MultiTypeIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>f1</SHORT-NAME>
              <TYPE-TREF>/App/uint8_t</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>f2</SHORT-NAME>
              <TYPE-TREF>/App/uint16_t</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>
        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>SrcType</SHORT-NAME>
          <PORTS>
            <P-PORT-PROTOTYPE><SHORT-NAME>P1</SHORT-NAME><PROVIDED-INTERFACE-TREF>/App/UnresolvedTypeIf</PROVIDED-INTERFACE-TREF></P-PORT-PROTOTYPE>
            <P-PORT-PROTOTYPE><SHORT-NAME>P2</SHORT-NAME><PROVIDED-INTERFACE-TREF>/App/MultiTypeIf</PROVIDED-INTERFACE-TREF></P-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>
        <COMPOSITION-SW-COMPONENT-TYPE>
          <SHORT-NAME>Comp</SHORT-NAME>
          <COMPONENTS>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>A</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>B</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
          </COMPONENTS>
          <CONNECTORS>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>ConnUnresolvedType</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/App/Comp/A</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/App/SrcType/P1</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/App/Comp/B</CONTEXT-COMPONENT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>ConnMultiType</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/App/Comp/A</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/App/SrcType/P2</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/App/Comp/B</CONTEXT-COMPONENT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>MissingIrefConn</SHORT-NAME>
              <PROVIDER-IREF><CONTEXT-COMPONENT-REF>/App/Comp/A</CONTEXT-COMPONENT-REF></PROVIDER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
          </CONNECTORS>
        </COMPOSITION-SW-COMPONENT-TYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert len(arch.interfaces) == 2
    by_name = {iface.name: iface for iface in arch.interfaces}

    c_unres = by_name["ConnUnresolvedType"]
    assert c_unres.protocol == "UNKNOWN"
    assert c_unres.data_type is None
    assert c_unres.fields == ["sig1"]

    c_multi = by_name["ConnMultiType"]
    assert c_multi.protocol == "CAN"
    assert c_multi.data_type is None
    assert c_multi.fields == ["f1", "f2"]

    warnings_text = " ".join(arch.warnings)
    assert "Unsupported explicit protocol 'SPI'" in warnings_text
    assert "Unresolved TYPE-TREF '/App/NoSuchType'" in warnings_text
    assert "Multiple distinct data types" in warnings_text
    assert "Skipped connector 'MissingIrefConn': missing PROVIDER-IREF or REQUESTER-IREF." in warnings_text


def test_missing_provider_iref_skips_connector_with_warning() -> None:
    """A connector with REQUESTER-IREF present and PROVIDER-IREF missing is skipped with warning."""
    xml_data = b"""<AUTOSAR>
  <COMPONENTS>
    <SW-COMPONENT-PROTOTYPE><SHORT-NAME>NodeA</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
    <SW-COMPONENT-PROTOTYPE><SHORT-NAME>NodeB</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
  </COMPONENTS>
  <CONNECTORS>
    <ASSEMBLY-SW-CONNECTOR>
      <SHORT-NAME>MissingProviderConn</SHORT-NAME>
      <REQUESTER-IREF><CONTEXT-COMPONENT-REF>NodeB</CONTEXT-COMPONENT-REF></REQUESTER-IREF>
    </ASSEMBLY-SW-CONNECTOR>
  </CONNECTORS>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    assert [(c.id, c.name) for c in arch.components] == [("C1", "NodeA"), ("C2", "NodeB")]
    assert arch.interfaces == []
    assert "Skipped connector 'MissingProviderConn': missing PROVIDER-IREF or REQUESTER-IREF." in arch.warnings


def test_duplicate_port_interface_and_datatype_paths_are_ambiguous() -> None:
    """Duplicate port, SR interface, and data-type paths emit warnings and stay unresolved."""
    xml_data = b"""<AUTOSAR xmlns="http://autosar.org/schema/r4.0">
  <AR-PACKAGES>
    <AR-PACKAGE>
      <SHORT-NAME>DupPkg</SHORT-NAME>
      <ELEMENTS>
        <IMPLEMENTATION-DATA-TYPE><SHORT-NAME>SharedType</SHORT-NAME></IMPLEMENTATION-DATA-TYPE>
        <IMPLEMENTATION-DATA-TYPE><SHORT-NAME>SharedType</SHORT-NAME></IMPLEMENTATION-DATA-TYPE>

        <SENDER-RECEIVER-INTERFACE protocol="CAN">
          <SHORT-NAME>DupIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE><SHORT-NAME>sigA</SHORT-NAME></VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>
        <SENDER-RECEIVER-INTERFACE protocol="UART">
          <SHORT-NAME>DupIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE><SHORT-NAME>sigB</SHORT-NAME></VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>

        <SENDER-RECEIVER-INTERFACE protocol="CAN">
          <SHORT-NAME>TypeDupIf</SHORT-NAME>
          <DATA-ELEMENTS>
            <VARIABLE-DATA-PROTOTYPE>
              <SHORT-NAME>speed</SHORT-NAME>
              <TYPE-TREF>/DupPkg/SharedType</TYPE-TREF>
            </VARIABLE-DATA-PROTOTYPE>
          </DATA-ELEMENTS>
        </SENDER-RECEIVER-INTERFACE>

        <APPLICATION-SW-COMPONENT-TYPE>
          <SHORT-NAME>CompType</SHORT-NAME>
          <PORTS>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>DupPort</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/DupPkg/TypeDupIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>DupPort</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/DupPkg/TypeDupIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>PortToDupIf</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/DupPkg/DupIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
            <P-PORT-PROTOTYPE>
              <SHORT-NAME>PortToDupType</SHORT-NAME>
              <PROVIDED-INTERFACE-TREF>/DupPkg/TypeDupIf</PROVIDED-INTERFACE-TREF>
            </P-PORT-PROTOTYPE>
          </PORTS>
        </APPLICATION-SW-COMPONENT-TYPE>

        <COMPOSITION-SW-COMPONENT-TYPE>
          <SHORT-NAME>Sys</SHORT-NAME>
          <COMPONENTS>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Node1</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
            <SW-COMPONENT-PROTOTYPE><SHORT-NAME>Node2</SHORT-NAME></SW-COMPONENT-PROTOTYPE>
          </COMPONENTS>
          <CONNECTORS>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>ConnDupPort</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/DupPkg/Sys/Node1</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/DupPkg/CompType/DupPort</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/DupPkg/Sys/Node2</CONTEXT-COMPONENT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>ConnDupIf</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/DupPkg/Sys/Node1</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/DupPkg/CompType/PortToDupIf</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/DupPkg/Sys/Node2</CONTEXT-COMPONENT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
            <ASSEMBLY-SW-CONNECTOR>
              <SHORT-NAME>ConnDupType</SHORT-NAME>
              <PROVIDER-IREF>
                <CONTEXT-COMPONENT-REF>/DupPkg/Sys/Node1</CONTEXT-COMPONENT-REF>
                <TARGET-P-PORT-REF>/DupPkg/CompType/PortToDupType</TARGET-P-PORT-REF>
              </PROVIDER-IREF>
              <REQUESTER-IREF>
                <CONTEXT-COMPONENT-REF>/DupPkg/Sys/Node2</CONTEXT-COMPONENT-REF>
              </REQUESTER-IREF>
            </ASSEMBLY-SW-CONNECTOR>
          </CONNECTORS>
        </COMPOSITION-SW-COMPONENT-TYPE>
      </ELEMENTS>
    </AR-PACKAGE>
  </AR-PACKAGES>
</AUTOSAR>
"""
    arch = extract_arxml_architecture(xml_data)
    by_name = {i.name: i for i in arch.interfaces}

    assert by_name["ConnDupPort"].protocol == "UNKNOWN"
    assert by_name["ConnDupPort"].data_type is None
    assert by_name["ConnDupPort"].fields == []

    assert by_name["ConnDupIf"].protocol == "UNKNOWN"
    assert by_name["ConnDupIf"].data_type is None
    assert by_name["ConnDupIf"].fields == []

    assert by_name["ConnDupType"].protocol == "CAN"
    assert by_name["ConnDupType"].data_type is None
    assert by_name["ConnDupType"].fields == ["speed"]

    warnings_text = " ".join(arch.warnings)
    assert "Duplicate IMPLEMENTATION-DATA-TYPE path '/DupPkg/SharedType'" in warnings_text
    assert "Duplicate SENDER-RECEIVER-INTERFACE path '/DupPkg/DupIf'" in warnings_text
    assert "Duplicate P-PORT-PROTOTYPE path '/DupPkg/CompType/DupPort'" in warnings_text
    assert "ambiguous duplicate provider port '/DupPkg/CompType/DupPort'" in warnings_text
    assert "ambiguous duplicate interface '/DupPkg/DupIf'" in warnings_text
    assert "Ambiguous duplicate TYPE-TREF '/DupPkg/SharedType'" in warnings_text

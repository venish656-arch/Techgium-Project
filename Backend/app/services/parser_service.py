import re
import xml.etree.ElementTree as ET
from typing import List, Tuple

from schemas.pipeline import ComponentSchema, FirmwareFunctionSchema

class ParserService:
    _C_CONTROL_KEYWORDS = re.compile(r"\b(if|else\s+if|for|while|switch|case)\b|&&|\|\||\?")
    _C_FUNC_PATTERN = re.compile(r"^(?:static\s+|inline\s+|extern\s+)?(?:const\s+)?[A-Za-z_][A-Za-z0-9_*\s]*?\s+([A-Za-z_][A-Za-z0-9_]*)\s*\([^;{}]*\)\s*\{", re.MULTILINE)

    _FINDING_RULES: List[Tuple[re.Pattern[str], str]] = [
        (re.compile(r"\bmemcpy\s*\("), "CWE-120: Unchecked memcpy() buffer copy"),
        (re.compile(r"\b(strcpy|strcat|sprintf|gets)\s*\("), "CWE-120: Unsafe unbounded string/buffer function"),
        (re.compile(r"STATIC_[A-Z0-9_]*KEY|0x27"), "CWE-798: Potential hardcoded diagnostic/crypto key"),
        (re.compile(r"Crc32_Calc|CRC32", re.IGNORECASE), "CWE-345: CRC32 integrity check without asymmetric signature"),
        (re.compile(r"g_SecurityUnlocked\s*=\s*1"), "CWE-287: Direct security unlock flag assignment"),
        (re.compile(r"Flash_Write"), "Privileged flash write operation without verified boot lock"),
        (re.compile(r"CanIf_|CanGw_|Can_Write"), "CAN frame routing without SecOC CMAC check"),
    ]

    @classmethod
    def parse_artifacts(cls,project_name: str,target_mcu: str,arxml_content: str | None = None,firmware_content: str | None = None,diagram_summary: str | None = None,) -> Tuple[List[ComponentSchema], List[FirmwareFunctionSchema], List[str]]:
        components = cls.parse_arxml(arxml_content, project_name, target_mcu)
        cls._enrich_from_diagram(components, diagram_summary)
        trust_boundaries = cls._derive_trust_boundaries(components, diagram_summary)
        functions = cls._parse_firmware(firmware_content)
        return components, functions, trust_boundaries

    @classmethod
    def parse_arxml(cls,arxml_content: str | None,project_name: str,target_mcu: str,) -> List[ComponentSchema]:
        components: List[ComponentSchema] = []
        if arxml_content and arxml_content.strip():
            try:
                root = ET.fromstring(arxml_content)
                seen_names: set[str] = set()
                for elem in root.iter():
                    tag = elem.tag.split("}")[-1]
                    if tag in {"APPLICATION-SW-COMPONENT-TYPE", "SERVICE-SW-COMPONENT-TYPE", "ECU-ABSTRACTION-SW-COMPONENT-TYPE", "COMPLEX-DEVICE-DRIVER-SW-COMPONENT-TYPE", "SW-COMPONENT-TYPE"}:
                        short_name = cls._child_text(elem, "SHORT-NAME")
                        if not short_name or short_name in seen_names:
                            continue
                        seen_names.add(short_name)
                        ports = cls._extract_ports(elem)
                        zone, comp_type, bus = cls._classify_component(short_name, ports)
                        comp_id = f"ecu-{cls._slugify(short_name)}"
                        port_desc = f" Ports: {', '.join(ports)}." if ports else ""
                        components.append(ComponentSchema(id=comp_id, name=short_name, source="AUTOSAR ARXML", type=comp_type, zone=zone, bus=bus, summary=f"Extracted from AUTOSAR XML ({tag}).{port_desc}"))
            except ET.ParseError:
                pass

        if not components:
            slug = cls._slugify(project_name) or "main"
            components = [
                ComponentSchema(id="ecu-ingress", name="External_Comm_Ingress", source="CV Diagram + ARXML", type="External Interface", zone="Untrusted", bus="Ethernet DoIP / CAN-FD", summary=f"External diagnostic and telemetry ingress for {project_name}."),
                ComponentSchema(id=f"ecu-{slug}", name=f"{project_name.replace(' ', '_')}_Core", source="AUTOSAR ARXML", type="AUTOSAR SWC", zone="DMZ", bus=f"{target_mcu} Internal RTE", summary=f"Primary controller targeting {target_mcu}."),
                ComponentSchema(id="ecu-ota", name="OtaBootloader_Swc", source="CV Diagram + ARXML", type="Bootloader", zone="Privileged Mesh", bus="Dual-Bank PFlash", summary="Stages firmware updates and validates image headers prior to swap."),
            ]
        return components

    @classmethod
    def enrich_from_diagram(cls,components: List[ComponentSchema],diagram_summary: str | None,) -> None:
        if not diagram_summary:
            return
        lower = diagram_summary.lower()
        existing_ids = {c.id for c in components}

        if ("obd" in lower or "doip" in lower or "external" in lower) and "ecu-doip" not in existing_ids:
            components.insert(0, ComponentSchema(id="ecu-doip", name="DoIP / OBD-II Interface", source="CV Diagram", type="External Interface", zone="Untrusted", bus="Ethernet DoIP (13400) / ISO-TP", summary="External diagnostic ingress detected from architecture diagram."))
        if ("hsm" in lower or "crypto" in lower or "security module" in lower) and "ecu-hsm" not in existing_ids:
            components.append(ComponentSchema(id="ecu-hsm", name="HsmCrypto_Driver", source="CV Diagram", type="Hardware Security", zone="Restricted Data Tier", bus="Internal HSM Mailbox", summary="Hardware-isolated cryptographic module detected in diagram."))

    @classmethod
    def derive_trust_boundaries(cls,components: List[ComponentSchema],diagram_summary: str | None,) -> List[str]:
        boundaries: List[str] = []
        zones = {c.zone for c in components}
        if "Untrusted" in zones:
            boundaries.append("Untrusted External Interface (OBD-II / DoIP) -> Gateway DMZ")
        if "DMZ" in zones and ("Internal Mesh" in zones or "Privileged Mesh" in zones):
            boundaries.append("Gateway DMZ -> Internal RTE / Safety-Critical Bus")
        if "Privileged Mesh" in zones or "Restricted Data Tier" in zones:
            boundaries.append("Application Core -> HSM & Bootloader Flash")
        if diagram_summary and not boundaries:
            boundaries.append("External Bus -> Primary ECU Core")
        return boundaries

    @classmethod
    def parse_firmware(cls, firmware_content: str | None) -> List[FirmwareFunctionSchema]:
        functions: List[FirmwareFunctionSchema] = []
        if firmware_content and firmware_content.strip():
            lines = firmware_content.splitlines()
            for match in cls._C_FUNC_PATTERN.finditer(firmware_content):
                func_name = match.group(1)
                if func_name in {"if", "for", "while", "switch"}:
                    continue
                start_line = firmware_content[: match.start()].count("\n") + 1
                body = cls._extract_brace_block(firmware_content, match.end() - 1)
                complexity = 1 + len(cls._C_CONTROL_KEYWORDS.findall(body))
                findings = [msg for pattern, msg in cls._FINDING_RULES if pattern.search(body)]
                functions.append(FirmwareFunctionSchema(id=f"fn-{cls._slugify(func_name)}", name=f"{func_name}()", file=f"firmware_upload.c:{start_line}", complexity=complexity, findings=findings))

            if not functions and lines:
                findings = [msg for pattern, msg in cls._FINDING_RULES if pattern.search(firmware_content)]
                functions.append(FirmwareFunctionSchema(id="fn-firmware-entry", name="Firmware_MainHandler()", file="firmware_upload.c:1", complexity=max(1, len(cls._C_CONTROL_KEYWORDS.findall(firmware_content))), findings=findings))

        if not functions:
            functions = [
                FirmwareFunctionSchema(id="fn-diag-rx", name="Diag_HandleRequest()", file="uds_gateway_handlers.c:14", complexity=8, findings=["CWE-120: Unchecked memcpy() buffer copy"]),
                FirmwareFunctionSchema(id="fn-ota-flash", name="Ota_VerifyAndFlash()", file="ota_bootloader.c:42", complexity=6, findings=["CWE-345: CRC32 integrity check without asymmetric signature"]),
            ]
        return functions

    @staticmethod
    def child_text(elem: ET.Element, local_tag: str) -> str | None:
        for child in elem:
            if child.tag.split("}")[-1] == local_tag and child.text:
                return child.text.strip()
        return None

    @classmethod
    def extract_ports(cls, elem: ET.Element) -> List[str]:
        ports: List[str] = []
        for sub in elem.iter():
            tag = sub.tag.split("}")[-1]
            if tag in {"R-PORT-PROTOTYPE", "P-PORT-PROTOTYPE"}:
                name = cls._child_text(sub, "SHORT-NAME")
                if name:
                    ports.append(name)
        return ports

    @staticmethod
    def classify_component(name: str, ports: List[str]) -> Tuple[str, str, str]:
        lower = name.lower()
        if "doip" in lower or "obd" in lower or "eth" in lower or "ingress" in lower:
            return "Untrusted", "External Interface", "Ethernet DoIP / ISO-TP"
        if "uds" in lower or "diag" in lower or "dcm" in lower:
            return "Internal Mesh", "Diagnostic Service", "Internal RTE / ISO-TP"
        if "ota" in lower or "boot" in lower or "flash" in lower:
            return "Privileged Mesh", "Bootloader", "Dual-Bank PFlash"
        if "hsm" in lower or "crypto" in lower or "secoc" in lower:
            return "Restricted Data Tier", "Hardware Security", "Internal HSM Mailbox"
        if "can" in lower or "gateway" in lower or "gw" in lower:
            bus = " <-> ".join(ports[:2]) if ports else "CAN-FD 5Mbps"
            return "DMZ", "AUTOSAR SWC", bus
        return "Internal Mesh", "AUTOSAR SWC", "Internal RTE"

    @staticmethod
    def extract_brace_block(source: str, open_brace_idx: int) -> str:
        depth = 0
        for idx in range(open_brace_idx, len(source)):
            ch = source[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return source[open_brace_idx : idx + 1]
        return source[open_brace_idx:]

    @staticmethod
    def slugify(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

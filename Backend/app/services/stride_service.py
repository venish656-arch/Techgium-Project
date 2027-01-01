from typing import Dict, List

from schemas.pipeline import ComponentSchema, FirmwareFunctionSchema, HungarianMatchSchema
from schemas.threat import AttackTreeBranchSchema, AttackTreeSchema, Severity, StrideCategory, ThreatResponse, Threat_Status

class StrideService:
    @classmethod
    def generate_threats(cls, components: List[ComponentSchema], functions: List[FirmwareFunctionSchema], matches: List[HungarianMatchSchema]) -> List[ThreatResponse]:
        comp_map: Dict[str, ComponentSchema] = {c.id: c for c in components}
        func_map: Dict[str, FirmwareFunctionSchema] = {f.id: f for f in functions}

        threats: List[ThreatResponse] = []
        counter = 1

        for match in matches:
            comp = comp_map.get(match.component_id)
            func = func_map.get(match.function_id)
            if not comp or not func:
                continue

            findings_text = " ".join(func.findings).lower()

            if "cwe-120" in findings_text or "memcpy" in findings_text:
                threats.append(cls._build_threat(
                    threat_id=f"TF-E{counter:02d}", title=f"Stack Buffer Overflow in {func.name}", stride=StrideCategory.elevation_of_privilege, comp=comp, func=func, cwe="CWE-120", likelihood=5, impact=5,
                    description=f"Unchecked buffer copy in {func.name} ({func.file}) allows oversized payloads from {comp.name} to overwrite stack frames and gain privileged execution.",
                    mitigation="Enforce explicit bounds checks before memcpy(), enable stack canaries (-fstack-protector-strong), and configure MPU non-executable stack regions.",
                    control_code="Bounds Check + Stack Canary + MPU NX",
                    attack_tree=AttackTreeSchema(rootgoal=f"Arbitrary Code Execution via {comp.name}", gate="OR", branches=[AttackTreeBranchSchema(step="Send Oversized Diagnostic / Bus Payload", gate="AND", leaves=[f"Attacker reaches {comp.bus or comp.name}", f"{func.name} executes unchecked buffer copy"]), AttackTreeBranchSchema(step="Redirect Control Flow", gate="AND", leaves=["Overwrite saved return address on stack", "Execute attacker-controlled payload"])]),
                ))
                counter += 1

            if "cwe-798" in findings_text or "hardcoded" in findings_text or "0x27" in findings_text:
                threats.append(cls._build_threat(
                    threat_id=f"TF-S{counter:02d}", title=f"Authentication Bypass via Hardcoded Key in {func.name}", stride=StrideCategory.spoofing, comp=comp, func=func, cwe="CWE-798", likelihood=4, impact=5,
                    description=f"{func.name} validates diagnostic/session access using a static key without HSM TRNG challenge-response, enabling unauthorized privileged access.",
                    mitigation="Replace static key comparison with HSM-generated 128-bit random seed, AES-CMAC / ECDSA challenge verification, and exponential lockout.",
                    control_code="HSM Challenge-Response + Attempt Lockout",
                    attack_tree=AttackTreeSchema(rootgoal="Unlock Privileged Diagnostic Session", gate="AND", branches=[AttackTreeBranchSchema(step="Obtain Static Secret", gate="OR", leaves=["Extract key from firmware binary", "Replay captured challenge/response frame"]), AttackTreeBranchSchema(step="Authenticate as Authorized Tester", gate="AND", leaves=[f"Send forged 0x27 SecurityAccess to {comp.name}"])]),
                ))
                counter += 1

            if "cwe-345" in findings_text or "crc32" in findings_text:
                threats.append(cls._build_threat(
                    threat_id=f"TF-T{counter:02d}", title=f"Unsigned Firmware Tampering in {func.name}", stride=StrideCategory.tampering, comp=comp, func=func, cwe="CWE-345", likelihood=4, impact=5,
                    description=f"{func.name} relies on CRC32 integrity without asymmetric signature verification, allowing attackers to flash modified firmware images.",
                    mitigation="Mandate ECDSA-P256 / Ed25519 signature verification via HSM root-of-trust before Flash_Write and enforce anti-rollback version counters.",
                    control_code="HSM ECDSA-P256 + Anti-Rollback",
                    attack_tree=AttackTreeSchema(rootgoal="Persist Malicious Firmware on Target MCU", gate="AND", branches=[AttackTreeBranchSchema(step="Craft Modified Firmware Image", gate="AND", leaves=["Patch firmware binary", "Recompute matching CRC32 header checksum"]), AttackTreeBranchSchema(step="Flash via Bootloader", gate="AND", leaves=[f"{func.name} skips asymmetric signature verification"])]),
                ))
                counter += 1

            if "secoc" in findings_text or "can" in comp.name.lower():
                threats.append(cls._build_threat(
                    threat_id=f"TF-D{counter:02d}", title=f"Unauthenticated Bus Flooding / Spoofing on {comp.name}", stride=StrideCategory.denial_of_service, comp=comp, func=func, cwe="CWE-306", likelihood=4, impact=4,
                    description=f"{comp.name} forwards or processes bus frames in {func.name} without SecOC CMAC authentication or rate limiting.",
                    mitigation="Enable AUTOSAR SecOC freshness & CMAC verification and enforce per-ID token-bucket rate limiting on gateway ingress.",
                    control_code="AUTOSAR SecOC + Rate Limiter",
                    attack_tree=AttackTreeSchema(rootgoal=f"Disrupt Safety Bus via {comp.name}", gate="OR", branches=[AttackTreeBranchSchema(step="Flood High-Priority Arbitration IDs", gate="AND", leaves=[f"Inject high-rate frames on {comp.bus or 'CAN-FD'}", "Starve legitimate safety-critical control frames"])]),
                ))
                counter += 1

        if not threats and components:
            primary = components[0]
            threats.append(cls._build_threat(
                threat_id="TF-R01", title=f"Missing Tamper-Evident Security Logging on {primary.name}", stride=StrideCategory.repudiation, comp=primary, func=functions[0] if functions else None, cwe="CWE-778", likelihood=3, impact=3,
                description=f"{primary.name} lacks cryptographically chained audit logging for diagnostic, configuration, and state-change events.",
                mitigation="Log security-relevant events to HSM-protected NVM with monotonic counters.",
                control_code="HSM Audit Log + Monotonic Counter",
                attack_tree=AttackTreeSchema(rootgoal="Perform Untraceable Unauthorized Action", gate="AND", branches=[AttackTreeBranchSchema(step="Execute Privileged Operation Without Audit Trail", gate="AND", leaves=[f"Access {primary.name} in {primary.zone} zone", "No tamper-evident log entry recorded"])]),
            ))

        return threats

    @classmethod
    def _build_threat(cls, threat_id: str, title: str, stride: StrideCategory, comp: ComponentSchema, func: FirmwareFunctionSchema | None, cwe: str, likelihood: int, impact: int, description: str, mitigation: str, control_code: str, attack_tree: AttackTreeSchema) -> ThreatResponse:
        risk_score = likelihood * impact
        return ThreatResponse(id=threat_id, title=title, stride=stride, severity=cls.classify_severity(risk_score), status=Threat_Status.open, component_id=comp.id, component_name=comp.name, function_name=func.name if func else None, cwe=cwe, likelihood=likelihood, impact=impact, risk_score=risk_score, description=description, mitigation=mitigation, control_code=control_code, attack_tree=attack_tree)

    @staticmethod
    def classify_severity(risk_score: int) -> Severity:
        if risk_score >= 17:
            return Severity.critical
        if risk_score >= 10:
            return Severity.high
        if risk_score >= 5:
            return Severity.medium
        return Severity.low

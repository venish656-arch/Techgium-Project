from enum import Enum
from typing import List, Literal
from pydantic import BaseModel, ConfigDict, Field

class StrideCategory(str, Enum):
    spoofing = "Spoofing"
    tampering = "Tampering"
    repudiation = "Repudiation"
    information_disclosure = "Information Disclosure"
    denial_of_service = "Denial of Service"
    elevation_of_privilege = "Elevation of Privilege"

class Severity(str, Enum):
    critical = "Critical"
    high = "High"
    medium = "Medium"
    low = "Low"

class Threat_Status(str, Enum):
    open = "Open"
    mitigated = "Mitigated"

class AttackTreeBranchSchema(BaseModel):
    step: str
    gate: Literal["AND", "OR"]
    leaves: List[str]

class AttackTreeSchema(BaseModel):
    rootgoal: str
    gate: Literal["AND", "OR"]
    branches: List[AttackTreeBranchSchema]

class ThreatResponse(BaseModel):
    id: str
    title: str
    stride: StrideCategory
    severity: Severity
    status: Threat_Status
    component_id: str
    component_name: str | None = None
    function_name: str | None = None
    cwe: str | None = None
    likelihood: int
    impact: int
    risk_score: int
    description: str
    mitigation: str
    control_code: str | None = None
    attack_tree: AttackTreeSchema
    model_config = ConfigDict(from_attributes=True)

class ThreatStatusUpdate(BaseModel):
    status: Threat_Status


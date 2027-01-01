from enum import Enum
from typing import List
from pydantic import BaseModel, ConfigDict, Field

from schemas.threat import ThreatResponse

class Status(str, Enum):
    matched = "MATCHED"
    review = "REVIEW"
    unmatched = "UNMATCHED"

class ComponentSchema(BaseModel):
    id: str
    name: str
    source: str
    type: str
    zone: str
    bus: str | None = None
    summary: str | None = None
    model_config = ConfigDict(from_attributes=True)

class FirmwareFunctionSchema(BaseModel):
    id: str
    name: str
    file: str 
    complexity: int
    findings: List[str]
    model_config = ConfigDict(from_attributes=True)

class HungarianMatchSchema(BaseModel):
    component_id: str
    function_id: str
    confidence: float
    signal_link: str
    method: str
    status: Status
    model_config = ConfigDict(from_attributes=True)

class PipelineAnalyzeRequest(BaseModel):
    name: str
    target_mcu: str
    description: str | None = None
    arxml_content: str | None = None
    firmware_content: str | None = None
    diagram_summary: str | None = None

class PipelineAnalyzeResponse(BaseModel):
    project_id: str
    name: str
    target_mcu: str
    trust_boundaries: List[str]
    components: List[ComponentSchema]
    firmware_functions: List[FirmwareFunctionSchema]
    hungarian_matches: List[HungarianMatchSchema]
    threats: List[ThreatResponse]


from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict

from schemas.threat import Threat_Status

class Verdict(str, Enum):
    passed = "PASS"
    failed = "FAIL"
    error = "ERROR"

class ValidationRunRequest(BaseModel):
    testId: str
    threatId: str
    threatStatus: Threat_Status

class ValidationRunResponse(BaseModel):
    test_id: str
    threat_id: str
    verdict: Verdict
    logs: str
    execution_time_ms: int
    executed_at: datetime
    model_config = ConfigDict(from_attributes=True)

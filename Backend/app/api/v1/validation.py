from fastapi import APIRouter
from schemas.validation import ValidationRunRequest, ValidationRunResponse
from services.validation_service import ValidationService

router = APIRouter(prefix="/validation", tags=["Validation"])

@router.post("/run", response_model=ValidationRunResponse)
def run_validation(payload: ValidationRunRequest) -> ValidationRunResponse:
    return ValidationService.run_validation(payload)

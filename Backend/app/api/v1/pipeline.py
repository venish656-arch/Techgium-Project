from fastapi import APIRouter
from core.security import generate_id
from schemas.pipeline import PipelineAnalyzeRequest, PipelineAnalyzeResponse
from services.matching_service import MatchingService
from services.parser_service import ParserService
from services.stride_service import StrideService

router = APIRouter(prefix="/pipeline", tags=["Pipeline"])

@router.post("/analyze", response_model=PipelineAnalyzeResponse)
def analyze_pipeline(payload: PipelineAnalyzeRequest) -> PipelineAnalyzeResponse:
    project_id = generate_id("proj")
    components, firmware_functions, trust_boundaries = ParserService.parse_artifacts(project_name=payload.name, target_mcu=payload.target_mcu, arxml_content=payload.arxml_content, firmware_content=payload.firmware_content, diagram_summary=payload.diagram_summary)
    hungarian_matches = MatchingService.match_components_to_functions(components, firmware_functions)
    threats = StrideService.generate_threats(components, firmware_functions, hungarian_matches)
    return PipelineAnalyzeResponse(project_id=project_id, name=payload.name, target_mcu=payload.target_mcu, trust_boundaries=trust_boundaries, components=components, firmware_functions=firmware_functions, hungarian_matches=hungarian_matches, threats=threats)

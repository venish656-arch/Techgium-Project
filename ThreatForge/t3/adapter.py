"""Compute a v1 design review plan from in-memory fictional inputs."""

from shared.models import Architecture, Plan, Source, check_plan
from t3.matcher import match_interfaces
from t3.parser import parse_sources
from t3.stride import generate_reviews

MODE = "implemented"


def analyze(architecture: Architecture, sources: list[Source]) -> Plan:
    """Parse inert text, assign interfaces and validate the linked review plan."""
    architecture = Architecture.model_validate(architecture)
    sources = [Source.model_validate(source) for source in sources]
    functions = parse_sources(sources)
    mappings = match_interfaces(architecture.interfaces, functions)
    threats, cases = generate_reviews(architecture, mappings)

    warnings = list(architecture.warnings)
    if not functions:
        warnings.append("No supported function definitions were extracted.")
    covered = {item.interface_id for item in threats}
    for mapping in mappings:
        key = mapping.interface_id
        if mapping.status == "unmatched":
            warnings.append(f"{key}: unmatched interface.")
        elif mapping.status == "review":
            warnings.append(f"{key}: provisional mapping requires review.")
        if key not in covered:
            warnings.append(f"{key}: no demonstration policy applies.")
    if threats:
        warnings.append("Synthetic design prompts only. No security validation performed.")

    plan = Plan(version="1.0", functions=functions, mappings=mappings,
                threats=threats, cases=cases, warnings=list(dict.fromkeys(warnings)))
    return check_plan(architecture, sources, plan)

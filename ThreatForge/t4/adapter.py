"""Public in-memory T4 boundary for fictional requirements."""
from shared.models import Plan, Results, check_results
from . import validation

MODE = "implemented"


def validate(plan: Plan) -> Results:
    """Validate using the native M7 path and enforce shared result identity."""
    return check_results(plan, validation.validate_plan(plan))

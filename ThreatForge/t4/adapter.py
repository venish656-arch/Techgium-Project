from shared.models import Plan, Results
from shared.samples import sample
MODE = 'mock'

def validate(plan: Plan) -> Results:
    # Fixture mode supports any case list but supplies no measured evidence.
    return Results(version='1.0', results=[
        dict(case_id=c.id, actual=c.expected, status='PASS',
             evidence='MOCK only. No test executed.', duration_ms=0)
        for c in plan.cases])
